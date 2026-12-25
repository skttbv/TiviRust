//! Minimal JNI glue for the TiviRust FFI boundary spike (AG-003).
//!
//! This crate is a `cdylib` that exposes one hand-written entry point to an
//! Android app: `NativeBridge.summarizePlaylist`, which parses an M3U
//! playlist with the real `tivirust-m3u` crate and returns a summary object,
//! or throws a typed `SummaryException` on a parse error.
//!
//! The FFI surface is deliberately manual: every class lookup, JVM method
//! signature, local reference and exception conversion is written here by
//! hand. The only `unsafe` in this crate is the `#[unsafe(no_mangle)]`
//! attribute required to export the JNI symbol under Rust 2024; there are no
//! `unsafe` blocks.
//!
//! # Contract (must match the Kotlin classes in `dev.tivirust.spike.jni`)
//!
//! * `NativeBridge.summarizePlaylist(m3u: String): PlaylistSummary`
//! * `PlaylistSummary(channelCount: Int, groupCount: Int, firstChannel: String, firstGroup: String?, names: List<String>)`
//! * Parse error: throws `SummaryException(line: Int, kind: String)`.
//!
//! `channelCount` is the number of parsed channels, `groupCount` the number
//! of distinct non-empty groups, `firstChannel` and `firstGroup` come from
//! the first channel (`firstGroup` is `null` when that channel has no
//! group), and `names` lists every channel name in input order. `kind` is a
//! stable code of the `M3uErrorKind` variant (for example
//! `ExtInfWithoutUrl`).

#![deny(unsafe_code)]
#![deny(missing_docs)]

use std::panic::{AssertUnwindSafe, catch_unwind};
use std::ptr;

use jni::JNIEnv;
use jni::objects::{JObject, JString, JValue};
use jni::sys::{jint, jobject};

/// Kotlin class that receives the summary fields, in the same order as its
/// primary constructor.
const SUMMARY_CLASS: &str = "dev/tivirust/spike/jni/PlaylistSummary";
/// JVM descriptor of `PlaylistSummary`'s primary constructor:
/// `(Int, Int, String, String?, List<String>)`.
const SUMMARY_CTOR_SIG: &str = "(IILjava/lang/String;Ljava/lang/String;Ljava/util/List;)V";

/// Kotlin exception thrown for parse errors.
const SUMMARY_EXCEPTION_CLASS: &str = "dev/tivirust/spike/jni/SummaryException";
/// JVM descriptor of `SummaryException(Int, String)`.
const SUMMARY_EXCEPTION_CTOR_SIG: &str = "(ILjava/lang/String;)V";

/// Exception thrown when a Rust panic is caught at the FFI boundary.
const PANIC_EXCEPTION_CLASS: &str = "java/lang/RuntimeException";

/// Summary of a successfully parsed playlist.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PlaylistSummary {
    /// Number of channels in the playlist.
    pub channel_count: u32,
    /// Number of distinct non-empty groups.
    pub group_count: u32,
    /// Name of the first channel.
    pub first_channel: String,
    /// Group of the first channel, if it has one.
    pub first_group: Option<String>,
    /// Names of all channels in input order.
    pub names: Vec<String>,
}

/// Parse failure mapped to the shared FFI contract.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SummaryError {
    /// 1-based input line reported by `tivirust-m3u`.
    pub line: u32,
    /// Stable `M3uErrorKind` variant code.
    pub kind: String,
}

/// Summarizes a synthetic M3U playlist using the real `tivirust-m3u` parser.
///
/// # Errors
///
/// Returns [`SummaryError`] when the parser rejects the input, mapping its
/// 1-based line and error kind without panicking.
pub fn summarize_playlist(m3u: &str) -> Result<PlaylistSummary, SummaryError> {
    let playlist = tivirust_m3u::parse(m3u).map_err(|error| SummaryError {
        line: u32::try_from(error.line()).unwrap_or(u32::MAX),
        kind: kind_code(error.kind()).to_owned(),
    })?;

    let channels = playlist.channels();
    // `Playlist` guarantees at least one channel, but we avoid indexing so a
    // future invariant change cannot panic across FFI.
    let Some(first) = channels.first() else {
        return Err(SummaryError {
            line: 1,
            kind: "EmptyPlaylist".to_owned(),
        });
    };

    let mut groups: Vec<&str> = Vec::new();
    for channel in channels {
        if let Some(group) = channel.group()
            && !group.is_empty()
            && !groups.contains(&group)
        {
            groups.push(group);
        }
    }

    Ok(PlaylistSummary {
        channel_count: u32::try_from(channels.len()).unwrap_or(u32::MAX),
        group_count: u32::try_from(groups.len()).unwrap_or(u32::MAX),
        first_channel: first.name().to_owned(),
        first_group: first.group().map(str::to_owned),
        names: channels
            .iter()
            .map(|channel| channel.name().to_owned())
            .collect(),
    })
}

/// Maps a parser error kind to a stable, payload-free variant code.
///
/// The codes match `format!("{:?}", kind)` for unit variants. The payload of
/// `InvalidChannel` is intentionally dropped from the FFI contract.
fn kind_code(kind: tivirust_m3u::M3uErrorKind) -> &'static str {
    use tivirust_m3u::M3uErrorKind as Kind;
    match kind {
        Kind::MissingHeader => "MissingHeader",
        Kind::ExtInfWithoutUrl => "ExtInfWithoutUrl",
        Kind::UrlWithoutExtInf => "UrlWithoutExtInf",
        Kind::MalformedExtInf => "MalformedExtInf",
        Kind::EmptyName => "EmptyName",
        Kind::EmptyPlaylist => "EmptyPlaylist",
        Kind::InvalidChannel(_) => "InvalidChannel",
    }
}

/// Runs `f`, turning a Rust panic into `Err(())` so it cannot unwind across
/// the FFI boundary.
fn guard_panics<T>(f: impl FnOnce() -> T) -> Result<T, ()> {
    catch_unwind(AssertUnwindSafe(f)).map_err(|_| ())
}

/// Builds a Kotlin `PlaylistSummary` from `summary`.
fn create_summary<'local>(
    env: &mut JNIEnv<'local>,
    summary: &PlaylistSummary,
) -> jni::errors::Result<JObject<'local>> {
    let class = env.find_class(SUMMARY_CLASS)?;
    let names = create_names_list(env, &summary.names)?;
    let first_channel: JObject<'local> = env.new_string(&summary.first_channel)?.into();
    let first_group: JObject<'local> = match &summary.first_group {
        Some(group) => env.new_string(group)?.into(),
        None => JObject::null(),
    };
    let channel_count = jint::try_from(summary.channel_count).unwrap_or(jint::MAX);
    let group_count = jint::try_from(summary.group_count).unwrap_or(jint::MAX);

    env.new_object(
        &class,
        SUMMARY_CTOR_SIG,
        &[
            JValue::Int(channel_count),
            JValue::Int(group_count),
            JValue::Object(&first_channel),
            JValue::Object(&first_group),
            JValue::Object(&names),
        ],
    )
}

/// Builds a `java.util.ArrayList<String>` with one entry per channel name.
///
/// Each name is a local reference; it is deleted right after `ArrayList.add`
/// copies it into the list, so a long playlist cannot exhaust the local
/// reference table.
fn create_names_list<'local>(
    env: &mut JNIEnv<'local>,
    names: &[String],
) -> jni::errors::Result<JObject<'local>> {
    let list_class = env.find_class("java/util/ArrayList")?;
    let list = env.new_object(&list_class, "()V", &[])?;
    for name in names {
        let item: JObject<'local> = env.new_string(name)?.into();
        env.call_method(
            &list,
            "add",
            "(Ljava/lang/Object;)Z",
            &[JValue::Object(&item)],
        )?;
        env.delete_local_ref(item)?;
    }
    Ok(list)
}

/// Throws a Kotlin `SummaryException(line, kind)` in the JVM.
fn throw_summary_error(env: &mut JNIEnv<'_>, error: &SummaryError) -> jni::errors::Result<()> {
    let class = env.find_class(SUMMARY_EXCEPTION_CLASS)?;
    let kind: JObject<'_> = env.new_string(&error.kind)?.into();
    let line = jint::try_from(error.line).unwrap_or(jint::MAX);
    let throwable = env.new_object(
        &class,
        SUMMARY_EXCEPTION_CTOR_SIG,
        &[JValue::Int(line), JValue::Object(&kind)],
    )?;
    env.throw(jni::objects::JThrowable::from(throwable))
}

/// Reads the Java string, parses it and materializes the result in the JVM.
///
/// A parse error is thrown as `SummaryException` and reported as `Ok(null)`;
/// returning `null` with a pending exception is the JNI convention. JNI-level
/// failures propagate as `Err`, in which case the caller returns `null` too.
fn dispatch(env: &mut JNIEnv<'_>, m3u: &JString<'_>) -> jni::errors::Result<jobject> {
    // `get_string` decodes Java's modified UTF-8 (CESU-8) into a Rust UTF-8
    // `String`, including supplementary-plane characters (e.g. emoji).
    let input: String = env.get_string(m3u)?.into();
    match summarize_playlist(&input) {
        Ok(summary) => {
            let object = create_summary(env, &summary)?;
            Ok(object.into_raw())
        }
        Err(error) => {
            throw_summary_error(env, &error)?;
            Ok(ptr::null_mut())
        }
    }
}

/// JNI entry point for `NativeBridge.summarizePlaylist(m3u: String)`.
///
/// `NativeBridge` is a Kotlin `object`, so the JVM method is an instance
/// method and receives `this` as the second argument.
///
/// On success it returns a local reference to a `PlaylistSummary`. On a parse
/// error it throws `SummaryException` and returns `null`; on a JNI failure it
/// returns `null` with the JVM exception already pending; on a Rust panic it
/// throws `RuntimeException` and returns `null`.
///
/// # Safety
///
/// The JVM invokes this symbol with a valid `JNIEnv` for the current thread
/// and a `java.lang.String` argument. It must not be called from anywhere
/// else. The returned local reference is owned by the JVM.
#[unsafe(no_mangle)]
#[allow(unsafe_code)]
pub extern "system" fn Java_dev_tivirust_spike_jni_NativeBridge_summarizePlaylist(
    mut env: JNIEnv<'_>,
    _this: JObject<'_>,
    m3u: JString<'_>,
) -> jobject {
    let outcome = guard_panics(|| dispatch(&mut env, &m3u));
    match outcome {
        Ok(Ok(object)) => object,
        Ok(Err(_)) => ptr::null_mut(),
        Err(()) => {
            // A panic must never unwind across FFI. Report it as a Java
            // exception; if even that fails there is nothing else to do.
            let _ = env.throw_new(
                PANIC_EXCEPTION_CLASS,
                "native panic caught in summarizePlaylist",
            );
            ptr::null_mut()
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const OK_FIXTURE: &str = include_str!("../../fixtures/playlist_ok.m3u");
    const UNGROUPED_FIXTURE: &str = include_str!("../../fixtures/playlist_ungrouped.m3u");
    const BAD_FIXTURE: &str = include_str!("../../fixtures/playlist_bad.m3u");

    #[test]
    fn summarizes_the_main_fixture_with_non_ascii_names_and_groups() {
        let summary = summarize_playlist(OK_FIXTURE).expect("fixture must parse");

        assert_eq!(summary.channel_count, 4);
        assert_eq!(summary.group_count, 2);
        assert_eq!(summary.first_channel, "Canal Ñandú — 24/7");
        assert_eq!(summary.first_group.as_deref(), Some("Ñandú Noticias"));
        assert_eq!(
            summary.names,
            vec![
                "Canal Ñandú — 24/7",
                "Cine de Prueba",
                "Noticias Test",
                "Canal Sin Grupo",
            ]
        );
    }

    #[test]
    fn maps_an_absent_first_group_to_none_and_preserves_astral_unicode() {
        let summary = summarize_playlist(UNGROUPED_FIXTURE).expect("fixture must parse");

        assert_eq!(summary.channel_count, 2);
        assert_eq!(summary.group_count, 1);
        assert_eq!(summary.first_channel, "Canal 🚀 Sin Grupo");
        assert_eq!(summary.first_group, None);
        assert_eq!(summary.names, vec!["Canal 🚀 Sin Grupo", "Cine de Prueba"]);
    }

    #[test]
    fn maps_the_invalid_fixture_to_line_and_kind() {
        let error = summarize_playlist(BAD_FIXTURE).expect_err("fixture must fail");

        assert_eq!(
            error,
            SummaryError {
                line: 2,
                kind: "ExtInfWithoutUrl".to_owned(),
            }
        );
    }

    #[test]
    fn maps_an_empty_input_to_missing_header_at_line_one() {
        let error = summarize_playlist("").expect_err("empty input must fail");

        assert_eq!(
            error,
            SummaryError {
                line: 1,
                kind: "MissingHeader".to_owned(),
            }
        );
    }

    #[test]
    fn kind_codes_are_stable_and_payload_free() {
        use tivirust_m3u::{M3uErrorKind, ValidationError};

        let cases = [
            (M3uErrorKind::MissingHeader, "MissingHeader"),
            (M3uErrorKind::ExtInfWithoutUrl, "ExtInfWithoutUrl"),
            (M3uErrorKind::UrlWithoutExtInf, "UrlWithoutExtInf"),
            (M3uErrorKind::MalformedExtInf, "MalformedExtInf"),
            (M3uErrorKind::EmptyName, "EmptyName"),
            (M3uErrorKind::EmptyPlaylist, "EmptyPlaylist"),
            (
                M3uErrorKind::InvalidChannel(ValidationError::EmptyStreamUrl),
                "InvalidChannel",
            ),
        ];
        for (kind, expected) in cases {
            assert_eq!(kind_code(kind), expected);
        }
    }

    #[test]
    fn guard_panics_turns_a_panic_into_an_error() {
        assert_eq!(guard_panics(|| 7_u8), Ok(7));
        assert_eq!(guard_panics(|| panic!("synthetic panic")), Err(()));
    }
}
