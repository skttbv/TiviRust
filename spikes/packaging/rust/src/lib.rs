//! Packaging spike: a minimal JNI `cdylib` around the real `tivirust-m3u` parser.
//!
//! The Android host calls [`Java_dev_tivirust_spike_packaging_NativeBridge_analyze`]
//! once with a synthetic M3U document and receives a line-oriented UTF-8 summary
//! (see [`analyze`]) that is either a channel/group summary or a mapped
//! [`tivirust_m3u::M3uError`] (1-based line + stable kind name + `Display`
//! message). The protocol is deliberately tiny: this spike measures APK
//! packaging, signing, size and reproducibility, not FFI ergonomics (that is the
//! JNI/UniFFI boundary spike).
//!
//! No third-party JNI crate is linked: [`jni_abi`] contains the minimal
//! invocation-table subset needed to read one Java `String` as UTF-16 and return
//! one Java `String`. The only `unsafe` code in the crate lives in this module
//! and is limited to that boundary plus `catch_unwind`.
//!
//! # Protocol (version 1)
//!
//! Success:
//!
//! ```text
//! OK
//! channels=<count>
//! groups=<count of distinct non-empty groups>
//! first=<first channel name>
//! first_group=<first channel group, empty if none>
//! names=<all channel names joined by " | ">
//! ```
//!
//! Error:
//!
//! ```text
//! ERROR
//! line=<1-based line reported by tivirust-m3u>
//! kind=<stable kind name>
//! message=<M3uError Display output>
//! ```
//!
//! Values never contain CR/LF (they are replaced by spaces); `=` is allowed in
//! values because consumers split on the first `=`. A JNI-layer failure or a
//! caught panic is reported as `ERROR` with `line=0` and `kind=JniError` or
//! `kind=Panic`.

mod jni_abi;

use std::ffi::c_void;
use std::panic::{AssertUnwindSafe, catch_unwind};

use jni_abi::{JNIEnv, jboolean, jsize, jstring};
use tivirust_m3u::{M3uErrorKind, parse};

/// Stable protocol kind name for a mapped parser error.
///
/// The Rust enum is not `#[non_exhaustive]`, so the match is exhaustive and a
/// new variant forces a compile error here instead of silently changing the
/// wire protocol.
fn kind_name(kind: M3uErrorKind) -> &'static str {
    match kind {
        M3uErrorKind::MissingHeader => "MissingHeader",
        M3uErrorKind::ExtInfWithoutUrl => "ExtInfWithoutUrl",
        M3uErrorKind::UrlWithoutExtInf => "UrlWithoutExtInf",
        M3uErrorKind::MalformedExtInf => "MalformedExtInf",
        M3uErrorKind::EmptyName => "EmptyName",
        M3uErrorKind::EmptyPlaylist => "EmptyPlaylist",
        M3uErrorKind::InvalidChannel(_) => "InvalidChannel",
    }
}

/// Replaces line breaks so a value can never break the line-oriented protocol.
fn one_line(value: &str) -> String {
    value.replace(['\r', '\n'], " ")
}

/// Runs the real parser and renders the line-oriented protocol (version 1).
///
/// Pure function: no JNI, no I/O, no globals. It is unit-tested on the host.
fn analyze(m3u: &str) -> String {
    match parse(m3u) {
        Ok(playlist) => {
            let channels = playlist.channels();
            let Some(first) = channels.first() else {
                // Defensive: Playlist's invariant is non-empty, so this should
                // be unreachable; report it instead of indexing and panicking.
                return "ERROR\nline=1\nkind=EmptyPlaylist\nmessage=playlist contains no channels\n"
                    .to_owned();
            };
            let mut groups: Vec<&str> = channels
                .iter()
                .filter_map(|channel| channel.group())
                .collect();
            groups.sort_unstable();
            groups.dedup();
            let names = channels
                .iter()
                .map(|channel| channel.name())
                .collect::<Vec<_>>()
                .join(" | ");
            format!(
                "OK\nchannels={}\ngroups={}\nfirst={}\nfirst_group={}\nnames={}\n",
                channels.len(),
                groups.len(),
                one_line(first.name()),
                one_line(first.group().unwrap_or("")),
                one_line(&names),
            )
        }
        Err(error) => format!(
            "ERROR\nline={}\nkind={}\nmessage={}\n",
            error.line(),
            kind_name(error.kind()),
            one_line(&error.to_string()),
        ),
    }
}

/// Reads a Java `String` as a Rust `String` through UTF-16 (all Unicode, no
/// modified-UTF-8 edge cases).
///
/// # Safety
///
/// `env` must be a valid `JNIEnv*` for the current JNI call and `input` must be
/// a valid local/global `jstring` reference or null.
unsafe fn read_java_string(env: *mut JNIEnv, input: jstring) -> Result<String, String> {
    if env.is_null() || input.is_null() {
        return Err("received null JNIEnv or Java string".to_owned());
    }
    // SAFETY: the JVM passes a valid env pointer; the table is read-only.
    let table = unsafe { &**env };
    // SAFETY: table layout is the JNI invocation table; input is a jstring.
    let len = unsafe { (table.GetStringLength)(env, input) };
    if len < 0 {
        return Err(format!("negative Java string length: {len}"));
    }
    let mut is_copy: jboolean = 0;
    // SAFETY: input is a valid jstring; is_copy is a valid out pointer.
    let chars = unsafe { (table.GetStringChars)(env, input, &mut is_copy) };
    if chars.is_null() {
        // SAFETY: clear a pending exception so Kotlin sees a normal return value.
        unsafe { (table.ExceptionClear)(env) };
        return Err("GetStringChars returned null".to_owned());
    }
    // SAFETY: GetStringChars guarantees `len` UTF-16 code units at `chars`
    // until the matching ReleaseStringChars call below.
    let units = unsafe { std::slice::from_raw_parts(chars, len as usize) }.to_vec();
    // SAFETY: matching release for the pointer obtained above.
    unsafe { (table.ReleaseStringChars)(env, input, chars) };
    Ok(String::from_utf16_lossy(&units))
}

/// Creates a Java `String` from Rust text via UTF-16.
///
/// # Safety
///
/// `env` must be a valid `JNIEnv*` for the current JNI call.
unsafe fn new_java_string(env: *mut JNIEnv, text: &str) -> jstring {
    if env.is_null() {
        return std::ptr::null_mut();
    }
    // SAFETY: the JVM passes a valid env pointer; the table is read-only.
    let table = unsafe { &**env };
    let units: Vec<u16> = text.encode_utf16().collect();
    let Ok(len) = jsize::try_from(units.len()) else {
        return std::ptr::null_mut();
    };
    // SAFETY: units is alive for the call and GetStringChars copies the data.
    let result = unsafe { (table.NewString)(env, units.as_ptr(), len) };
    if result.is_null() {
        // SAFETY: clearing is safe when no exception is pending too.
        let pending = unsafe { (table.ExceptionCheck)(env) };
        if pending != 0 {
            // SAFETY: there is a pending exception; clear it before returning.
            unsafe { (table.ExceptionClear)(env) };
        }
    }
    result
}

/// JNI entry point: `NativeBridge.analyze(String): String`.
///
/// Exported name follows the JNI mangling rule for
/// `dev.tivirust.spike.packaging.NativeBridge.analyze` (no overloads).
///
/// # Safety
///
/// Called only by the JVM with a valid `JNIEnv*`, a class reference and a
/// `jstring` argument (or null). Never call it directly from Rust.
#[unsafe(no_mangle)]
pub extern "system" fn Java_dev_tivirust_spike_packaging_NativeBridge_analyze(
    env: *mut JNIEnv,
    _class: *mut c_void,
    input: jstring,
) -> jstring {
    // A panic must never unwind across the JNI boundary (that aborts the app).
    let outcome = catch_unwind(AssertUnwindSafe(|| {
        // SAFETY: the JVM guarantees env/input validity for this call.
        let text = unsafe { read_java_string(env, input) }?;
        Ok::<String, String>(analyze(&text))
    }));
    let output = match outcome {
        Ok(Ok(summary)) => summary,
        Ok(Err(message)) => format!(
            "ERROR\nline=0\nkind=JniError\nmessage={}\n",
            one_line(&message)
        ),
        Err(_) => "ERROR\nline=0\nkind=Panic\nmessage=internal panic captured\n".to_owned(),
    };
    // SAFETY: env is the same valid JNIEnv* passed to the entry point.
    unsafe { new_java_string(env, &output) }
}

#[cfg(test)]
mod tests {
    use super::*;

    const VALID_FIXTURE: &str = include_str!("../../fixtures/valid.invalid.m3u");
    const INVALID_FIXTURE: &str = include_str!("../../fixtures/invalid.invalid.m3u");

    fn line<'a>(protocol: &'a str, key: &str) -> Option<&'a str> {
        protocol
            .lines()
            .find_map(|entry| entry.strip_prefix(key)?.strip_prefix('='))
    }

    #[test]
    fn valid_fixture_reports_real_parser_summary() {
        let protocol = analyze(VALID_FIXTURE);
        let lines: Vec<&str> = protocol.lines().collect();

        assert_eq!(lines[0], "OK");
        assert_eq!(lines[1], "channels=4");
        assert_eq!(lines[2], "groups=2");
        assert_eq!(lines[3], "first=Canal Ñandú — 24/7");
        assert_eq!(lines[4], "first_group=Noticias");
        assert_eq!(
            lines[5],
            "names=Canal Ñandú — 24/7 | Noticias 24h | Deportes X | Señal sin grupo"
        );
        assert_eq!(lines.len(), 6);
    }

    #[test]
    fn invalid_fixture_maps_error_line_and_kind() {
        let protocol = analyze(INVALID_FIXTURE);

        assert_eq!(protocol.lines().next(), Some("ERROR"));
        assert_eq!(line(&protocol, "line"), Some("4"));
        assert_eq!(line(&protocol, "kind"), Some("ExtInfWithoutUrl"));
        assert_eq!(
            line(&protocol, "message"),
            Some("line 4: missing stream URL after #EXTINF")
        );
    }

    #[test]
    fn fixture_urls_are_synthetic_invalid_hosts() {
        for fixture in [VALID_FIXTURE, INVALID_FIXTURE] {
            for url in fixture
                .lines()
                .filter(|entry| entry.starts_with("https://"))
            {
                assert!(url.contains(".invalid/"), "unexpected fixture URL: {url}");
            }
        }
    }

    #[test]
    fn empty_input_reports_missing_header() {
        let protocol = analyze("");

        assert_eq!(line(&protocol, "line"), Some("1"));
        assert_eq!(line(&protocol, "kind"), Some("MissingHeader"));
    }

    #[test]
    fn malformed_extinf_is_reported_without_panicking() {
        let protocol = analyze("#EXTM3U\n#EXTINF not-a-directive\n");

        assert_eq!(protocol.lines().next(), Some("ERROR"));
        assert_eq!(line(&protocol, "kind"), Some("MalformedExtInf"));
    }

    #[test]
    fn url_without_extinf_is_a_mapped_error() {
        let protocol = analyze("#EXTM3U\nhttps://stream.invalid/orphan.m3u8\n");

        assert_eq!(line(&protocol, "line"), Some("2"));
        assert_eq!(line(&protocol, "kind"), Some("UrlWithoutExtInf"));
    }

    #[test]
    fn control_characters_never_break_the_protocol() {
        let protocol = analyze("#EXTM3U\n#EXTINF:-1,Name\r\nhttps://stream.invalid/x.m3u8\r\n");

        assert_eq!(protocol.lines().next(), Some("OK"));
        assert_eq!(line(&protocol, "channels"), Some("1"));
        assert_eq!(line(&protocol, "first"), Some("Name"));
    }
}
