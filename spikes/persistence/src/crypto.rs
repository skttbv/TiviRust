//! Field-level AES-256-GCM cryptography and the desktop-only test key host.
//!
//! # What this is (and is not)
//!
//! - Envelopes use AES-256-GCM with a 96-bit random nonce and a 128-bit tag; the
//!   ciphertext is stored as `ciphertext || tag` (48 bytes for a 32-byte key).
//! - AAD is `tivirust.secret.v1\0<purpose>\0<table>\0<owner_id>\0<field>` (see [`Aad`]).
//! - [`DesktopKeyHost`] is a **desktop test simulator**, not Android Keystore: it keeps a
//!   KEK in process memory and wraps/unwraps data keys with AES-256-GCM. It exists only to
//!   exercise the wrap → unwrap → envelope flow and key-loss/key-rotation paths on a host.
//!   It provides no hardware backing, no non-exportability and no TEE/StrongBox guarantee.
//! - [`FingerprintKey`] computes `HMAC-SHA-256` over the exact stream URL (no canonicalisation).

use std::fmt;

use aes_gcm::Aes256Gcm;
use aes_gcm::aead::{Aead, KeyInit, Payload, array::Array};
use hmac::{Hmac, Mac};
use sha2::Sha256;
use zeroize::{Zeroize, Zeroizing};

use crate::error::StorageError;

/// Envelope format version written to `secret_envelopes.envelope_version`.
pub const ENVELOPE_VERSION: i64 = 1;
/// AES-256 key length in bytes.
pub const KEY_LEN: usize = 32;
/// GCM nonce length in bytes (96 bits).
pub const NONCE_LEN: usize = 12;
/// GCM authentication tag length in bytes (128 bits).
pub const TAG_LEN: usize = 16;
/// Version byte of the desktop key-wrap blob format (host-defined in production).
pub const WRAP_VERSION: u8 = 1;
/// Domain separation prefix for field envelope AAD.
pub const SECRET_AAD_PREFIX: &str = "tivirust.secret.v1";
/// Domain separation prefix for key-wrap AAD.
pub const KEYWRAP_AAD_PREFIX: &str = "tivirust.keywrap.v1";

/// Closed catalogue of encrypted field purposes, mirrored in `secret_purposes`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Purpose {
    /// M3U or Xtream source URL (may contain credentials).
    SourceUrl,
    /// Xtream username.
    SourceUsername,
    /// Xtream password.
    SourcePassword,
    /// XMLTV EPG source URL.
    EpgSourceUrl,
    /// Per-channel stream URL (always encrypted, including Xtream-derived URLs).
    ChannelStreamUrl,
    /// Per-channel logo URL.
    ChannelLogoUrl,
    /// EPG channel icon URL.
    EpgChannelIconUrl,
}

impl Purpose {
    /// Every purpose admitted by the v1 schema.
    pub const ALL: [Purpose; 7] = [
        Purpose::SourceUrl,
        Purpose::SourceUsername,
        Purpose::SourcePassword,
        Purpose::EpgSourceUrl,
        Purpose::ChannelStreamUrl,
        Purpose::ChannelLogoUrl,
        Purpose::EpgChannelIconUrl,
    ];

    /// Stable identifier stored in `secret_envelopes.purpose`.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::SourceUrl => "source.url",
            Self::SourceUsername => "source.username",
            Self::SourcePassword => "source.password",
            Self::EpgSourceUrl => "epg_source.url",
            Self::ChannelStreamUrl => "channel.stream_url",
            Self::ChannelLogoUrl => "channel.logo_url",
            Self::EpgChannelIconUrl => "epg_channel.icon_url",
        }
    }

    /// Owning table for the AAD binding.
    pub const fn table(self) -> &'static str {
        match self {
            Self::SourceUrl | Self::SourceUsername | Self::SourcePassword => "sources",
            Self::EpgSourceUrl => "epg_sources",
            Self::ChannelStreamUrl | Self::ChannelLogoUrl => "channels",
            Self::EpgChannelIconUrl => "epg_channels",
        }
    }

    /// Owning column for the AAD binding.
    pub const fn field(self) -> &'static str {
        match self {
            Self::SourceUrl => "url",
            Self::SourceUsername => "username",
            Self::SourcePassword => "password",
            Self::EpgSourceUrl => "url",
            Self::ChannelStreamUrl => "stream_url",
            Self::ChannelLogoUrl => "logo_url",
            Self::EpgChannelIconUrl => "icon_url",
        }
    }

    /// Parses a purpose identifier from the database.
    pub fn parse(value: &str) -> Option<Self> {
        Self::ALL
            .into_iter()
            .find(|purpose| purpose.as_str() == value)
    }
}

/// Additional authenticated data binding an envelope to purpose, table, owner id and field.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Aad {
    purpose: Purpose,
    owner_id: i64,
}

impl Aad {
    /// Builds the AAD for `owner_id` and the purpose's table/field.
    pub fn new(purpose: Purpose, owner_id: i64) -> Self {
        Self { purpose, owner_id }
    }

    /// Purpose bound by this AAD.
    pub fn purpose(&self) -> Purpose {
        self.purpose
    }

    /// Owner row id bound by this AAD.
    pub fn owner_id(&self) -> i64 {
        self.owner_id
    }

    /// Canonical encoding: `tivirust.secret.v1\0<purpose>\0<table>\0<id>\0<field>`.
    pub fn encode(&self) -> Vec<u8> {
        format!(
            "{SECRET_AAD_PREFIX}\0{}\0{}\0{}\0{}",
            self.purpose.as_str(),
            self.purpose.table(),
            self.owner_id,
            self.purpose.field()
        )
        .into_bytes()
    }
}

/// Output of sealing one field.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SealedField {
    /// 96-bit random nonce.
    pub nonce: [u8; NONCE_LEN],
    /// `ciphertext || tag` (tag is the trailing 16 bytes).
    pub ciphertext: Vec<u8>,
}

/// AES-256-GCM data key for field envelopes. Zeroised on drop; `Debug` redacted.
pub struct EnvelopeKey {
    key_id: String,
    key: [u8; KEY_LEN],
}

impl fmt::Debug for EnvelopeKey {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("EnvelopeKey")
            .field("key_id", &self.key_id)
            .field("key", &"<redacted>")
            .finish()
    }
}

impl Drop for EnvelopeKey {
    fn drop(&mut self) {
        self.key.zeroize();
    }
}

impl EnvelopeKey {
    /// Generates a fresh random 32-byte key from the OS CSPRNG.
    pub fn generate(key_id: impl Into<String>) -> Result<Self, StorageError> {
        Ok(Self {
            key_id: key_id.into(),
            key: random_array::<KEY_LEN>()?,
        })
    }

    /// Builds a key from raw bytes (tests, deterministic vectors, unwrapped material).
    pub fn from_bytes(key_id: impl Into<String>, key: [u8; KEY_LEN]) -> Self {
        Self {
            key_id: key_id.into(),
            key,
        }
    }

    /// Identifier of this key (non-secret).
    pub fn key_id(&self) -> &str {
        &self.key_id
    }

    /// Seals `plaintext` under a fresh random nonce with the given AAD.
    pub fn seal(&self, aad: &Aad, plaintext: &[u8]) -> Result<SealedField, StorageError> {
        let nonce = random_array::<NONCE_LEN>()?;
        let cipher = Aes256Gcm::new(&Array::<u8, _>(self.key));
        let nonce_array = Array::<u8, _>(nonce);
        let ciphertext = cipher
            .encrypt(
                &nonce_array,
                Payload {
                    msg: plaintext,
                    aad: &aad.encode(),
                },
            )
            .map_err(|_| StorageError::CryptoFailed("aes-gcm seal failed"))?;
        if ciphertext.len() < TAG_LEN {
            return Err(StorageError::CryptoFailed("sealed output shorter than tag"));
        }
        Ok(SealedField { nonce, ciphertext })
    }

    /// Opens a sealed field, authenticating nonce, ciphertext and AAD.
    ///
    /// Any mismatch (tampered bytes, wrong key, wrong AAD or truncated input) yields
    /// [`StorageError::DecryptFailed`] with the (non-secret) purpose name.
    pub fn open(
        &self,
        aad: &Aad,
        nonce: &[u8],
        ciphertext: &[u8],
    ) -> Result<Vec<u8>, StorageError> {
        let failed = || StorageError::DecryptFailed {
            purpose: aad.purpose().as_str().to_string(),
        };
        let nonce_bytes: [u8; NONCE_LEN] = nonce.try_into().map_err(|_| failed())?;
        let cipher = Aes256Gcm::new(&Array::<u8, _>(self.key));
        let nonce_array = Array::<u8, _>(nonce_bytes);
        cipher
            .decrypt(
                &nonce_array,
                Payload {
                    msg: ciphertext,
                    aad: &aad.encode(),
                },
            )
            .map_err(|_| failed())
    }
}

/// HMAC-SHA-256 key used for `channels.url_fingerprint`. Zeroised on drop; `Debug` redacted.
pub struct FingerprintKey {
    key_id: String,
    key: [u8; KEY_LEN],
}

impl fmt::Debug for FingerprintKey {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("FingerprintKey")
            .field("key_id", &self.key_id)
            .field("key", &"<redacted>")
            .finish()
    }
}

impl Drop for FingerprintKey {
    fn drop(&mut self) {
        self.key.zeroize();
    }
}

impl FingerprintKey {
    /// Generates a fresh random 32-byte key from the OS CSPRNG.
    pub fn generate(key_id: impl Into<String>) -> Result<Self, StorageError> {
        Ok(Self {
            key_id: key_id.into(),
            key: random_array::<KEY_LEN>()?,
        })
    }

    /// Builds a key from raw bytes.
    pub fn from_bytes(key_id: impl Into<String>, key: [u8; KEY_LEN]) -> Self {
        Self {
            key_id: key_id.into(),
            key,
        }
    }

    /// Identifier of this key (non-secret).
    pub fn key_id(&self) -> &str {
        &self.key_id
    }

    /// Computes `HMAC-SHA-256(key, url_utf8)` over the exact URL string.
    pub fn fingerprint(&self, url: &str) -> Result<[u8; 32], StorageError> {
        let mut mac = Hmac::<Sha256>::new_from_slice(&self.key)
            .map_err(|_| StorageError::CryptoFailed("hmac key rejected"))?;
        mac.update(url.as_bytes());
        let tag = mac.finalize().into_bytes();
        let mut out = [0u8; 32];
        out.copy_from_slice(&tag);
        Ok(out)
    }
}

/// Desktop-only stand-in for the host Keystore (wrap/unwrap data keys).
///
/// **Not Android Keystore.** The KEK is an ordinary in-memory key; a real host would
/// hold a non-exportable Keystore key and never expose its bytes to Rust. This simulator
/// lets tests and benchmarks exercise `crypto_keys.wrapped_material`, wrong-host key loss,
/// and key rotation without depending on Android.
pub struct DesktopKeyHost {
    kek: [u8; KEY_LEN],
}

impl fmt::Debug for DesktopKeyHost {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("DesktopKeyHost")
            .field("kek", &"<redacted>")
            .finish()
    }
}

impl Drop for DesktopKeyHost {
    fn drop(&mut self) {
        self.kek.zeroize();
    }
}

impl DesktopKeyHost {
    /// Creates a simulator host with a fresh random KEK.
    pub fn generate() -> Result<Self, StorageError> {
        Ok(Self {
            kek: random_array::<KEY_LEN>()?,
        })
    }

    /// Creates a simulator host with a fixed KEK (tests only).
    pub fn from_kek(kek: [u8; KEY_LEN]) -> Self {
        Self { kek }
    }

    /// Wraps a 32-byte data key: `[version=1][nonce 12][ciphertext+tag]`.
    ///
    /// AAD is `tivirust.keywrap.v1\0<key_id>\0<usage>`.
    pub fn wrap_key(
        &self,
        key_id: &str,
        usage: &str,
        raw_key: &[u8; KEY_LEN],
    ) -> Result<Vec<u8>, StorageError> {
        let nonce = random_array::<NONCE_LEN>()?;
        let cipher = Aes256Gcm::new(&Array::<u8, _>(self.kek));
        let nonce_array = Array::<u8, _>(nonce);
        let aad = keywrap_aad(key_id, usage);
        let sealed = cipher
            .encrypt(
                &nonce_array,
                Payload {
                    msg: raw_key.as_slice(),
                    aad: &aad,
                },
            )
            .map_err(|_| StorageError::CryptoFailed("key wrap failed"))?;
        let mut blob = Vec::with_capacity(1 + NONCE_LEN + sealed.len());
        blob.push(WRAP_VERSION);
        blob.extend_from_slice(&nonce);
        blob.extend_from_slice(&sealed);
        Ok(blob)
    }

    /// Unwraps a data key produced by [`Self::wrap_key`].
    ///
    /// A malformed blob or an authentication failure (e.g. a backup restored on another
    /// device with a different KEK) yields [`StorageError::KeyInvalid`].
    pub fn unwrap_key(
        &self,
        key_id: &str,
        usage: &str,
        wrapped: &[u8],
    ) -> Result<Zeroizing<[u8; KEY_LEN]>, StorageError> {
        let invalid = || StorageError::KeyInvalid {
            key_id: key_id.to_string(),
        };
        let expected_len = 1 + NONCE_LEN + KEY_LEN + TAG_LEN;
        if wrapped.len() != expected_len || wrapped[0] != WRAP_VERSION {
            return Err(invalid());
        }
        let nonce_bytes: [u8; NONCE_LEN] = wrapped[1..1 + NONCE_LEN]
            .try_into()
            .map_err(|_| invalid())?;
        let ciphertext = &wrapped[1 + NONCE_LEN..];
        let cipher = Aes256Gcm::new(&Array::<u8, _>(self.kek));
        let nonce_array = Array::<u8, _>(nonce_bytes);
        let aad = keywrap_aad(key_id, usage);
        let mut plaintext = cipher
            .decrypt(
                &nonce_array,
                Payload {
                    msg: ciphertext,
                    aad: &aad,
                },
            )
            .map_err(|_| invalid())?;
        if plaintext.len() != KEY_LEN {
            plaintext.zeroize();
            return Err(invalid());
        }
        let mut out = [0u8; KEY_LEN];
        out.copy_from_slice(&plaintext);
        plaintext.zeroize();
        Ok(Zeroizing::new(out))
    }
}

fn keywrap_aad(key_id: &str, usage: &str) -> Vec<u8> {
    format!("{KEYWRAP_AAD_PREFIX}\0{key_id}\0{usage}").into_bytes()
}

fn random_array<const N: usize>() -> Result<[u8; N], StorageError> {
    let mut bytes = [0u8; N];
    getrandom::fill(&mut bytes).map_err(|_| StorageError::CryptoFailed("csprng unavailable"))?;
    Ok(bytes)
}

/// Fills a fixed-size array with cryptographically random bytes from the OS CSPRNG.
pub fn random_bytes<const N: usize>() -> Result<[u8; N], StorageError> {
    random_array::<N>()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn aad_layout_matches_annex() {
        let aad = Aad::new(Purpose::ChannelStreamUrl, 101);
        assert_eq!(
            aad.encode(),
            b"tivirust.secret.v1\0channel.stream_url\0channels\0101\0stream_url".to_vec()
        );
        let source = Aad::new(Purpose::SourcePassword, 3);
        assert_eq!(
            source.encode(),
            b"tivirust.secret.v1\0source.password\0sources\03\0password".to_vec()
        );
    }

    #[test]
    fn debug_redacts_key_material() {
        let key = EnvelopeKey::from_bytes("env-test", [7u8; KEY_LEN]);
        let rendered = format!("{key:?}");
        assert!(rendered.contains("<redacted>"));
        assert!(!rendered.contains("07070707"));
        let fingerprint = FingerprintKey::from_bytes("fp-test", [9u8; KEY_LEN]);
        assert!(format!("{fingerprint:?}").contains("<redacted>"));
        let host = DesktopKeyHost::from_kek([3u8; KEY_LEN]);
        assert!(format!("{host:?}").contains("<redacted>"));
    }
}
