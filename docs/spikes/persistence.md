# Anexo AG-007: evidencia de persistencia y credenciales

- **Estado:** anexo de evidencia del [ADR-0006](../adr/0006-persistence-and-credentials.md), **Aceptado** el 2026-12-25. Actualizado el 2026-12-25 con el estado de validación de escritorio de la ola 2 (§9).
- **Fecha:** 2026-12-24 (evidencia documental); actualización 2026-12-25 (spike de escritorio)
- **Issue:** [#18](https://github.com/skttbv/TiviRust/issues/18) (AG-007)
- **Alcance:** matriz de opciones con fuentes, fechas y versiones; detalle de cifrado y modelo de amenaza; DDL propuesto; identidad de canales; plan de migraciones, pruebas y rendimiento; registro de riesgos; validación de escritorio de la ola 2 (§9). **No decide por sí solo ni contiene código de producto**; la decisión está en el ADR. El spike de la ola 2 vive aislado en `spikes/persistence/`, fuera del workspace y de la app.

Este documento reúne la evidencia que no debe inflar el [ADR-0006](../adr/0006-persistence-and-credentials.md). No repite la decisión: la desarrolla y la hace revisable por un implementador.

## 0. Método, fuentes y límites

- **Investigación documental** sobre documentación oficial, crates.io, repositorios y Maven Central, consultada el **2026-12-24**. Cada afirmación externa lleva su fuente; las versiones son una foto de esa fecha y deben revalidarse al fijar `Cargo.lock`.
- **Comprobaciones locales (2026-12-24):** resolución de dependencias con `cargo metadata` en un directorio temporal (sin compilar SQLite ni SQLCipher), lectura de cabeceras de los crates descargados y de metadatos de Maven; `git` local. No se ejecutó ningún build Android/NDK, no hay emulador ni TV y no se midió rendimiento.
- **Validación de escritorio (2026-12-25):** spike aislado en `spikes/persistence/` con `rusqlite` `bundled`, migración, consultas representativas, AES-256-GCM de campo con AAD, reglas de identidad y benchmark sobre datos sintéticos 3.000/50.000 en un host macOS. Resultados, comandos y límites en §9. Sigue sin ejecutarse build Android/NDK, Keystore real, Auto Backup ni prueba en TV o emulador.
- **Marcas:** **[V]** verificado en fuente oficial o con la comprobación local indicada; **[I]** inferencia o recomendación técnica; **[NV]** no verificado, a validar en spike o dispositivo.
- **Datos:** todos los ejemplos son sintéticos y usan dominios `.invalid` o `.test`. No hay listas, URLs ni credenciales reales. Los tamaños del escenario 3.000/50.000 son datos de diseño, no mediciones.
- **Fecha de evidencia:** 2026-12-24 (documental) y 2026-12-25 (spike de escritorio). Las cifras de §6.4 son **objetivos**; las únicas mediciones reales son las de §9, en host macOS y con datos sintéticos, no en Android/TV.

## 1. Matriz de opciones

### 1.1 Motor SQLite: `rusqlite` frente a `sqlx`

| Dimensión | `rusqlite` 0.44.0 + `bundled` | `sqlx` 0.9.1 + `sqlite-bundled` |
|---|---|---|
| Versión y fecha | 0.44.0 (2026-12-10); `libsqlite3-sys` 0.41.0 | 0.9.1 (2026-11-18); `sqlx-sqlite` 0.9.1 con `libsqlite3-sys` 0.40.0 |
| Licencia | MIT | MIT OR Apache-2.0 |
| MSRV | 1.89.0 (toolchain del repo: 1.98.1) | 1.94.0 (compatible) |
| Mantenimiento | Muy activo: releases 0.41–0.44 entre 2026-10 y 2026-12; último commit 2026-12-23 | Activo: último commit 2026-12-20; el repo redirige de `launchbadge/sqlx` a `transact-rs/sqlx` |
| SQLite embebido | **3.55.0** con `bundled` | **3.54.1** con `sqlite-bundled` (la feature `sqlite` ya lo embebe) |
| Build Android/NDK | Compila el amalgamado C con `cc` + NDK (`cargo-ndk` o `CC_<target>`/`AR_<target>`). Sin runtime extra | Mismo camino `cc` + NDK **más** runtime async (Tokio/async-std/smol) y macros |
| Modelo | Síncrono; sin runtime | **Async obligatorio**: hay que elegir runtime; el driver SQLite usa hilo trabajador y canales |
| Migraciones | `migrate` no viene de serie; `rusqlite_migration` 2.9.0 **no es compatible** con rusqlite 0.44 (pide `^0.43.0`) → migrador propio con `PRAGMA user_version` | Feature `migrate`, `sqlx::migrate!` y `sqlx-cli`; macros `query!` con `DATABASE_URL` o modo offline (`.sqlx`) |
| Dependencias observadas | 23 paquetes (`cargo metadata`, sin compilar) | 150 paquetes con `runtime-tokio + sqlite + migrate`; `tokio` 1.55.0 |
| SQLCipher | Sí: `bundled-sqlcipher` / `bundled-sqlcipher-vendored-openssl` | **No**: sin feature; issue abierta [#3626](https://github.com/transact-rs/sqlx/issues/3626) |
| Avisos conocidos | `RUSTSEC-2026-0459` afecta a `libsqlite3-sys` <0.39.0; 0.41.0 no afectado | `RUSTSEC-2024-0363` afecta a `sqlx` ≤0.8.0; 0.9.1 no afectado |
| `unsafe` | FFI interno en la dependencia (544 coincidencias en `src` de rusqlite 0.44.0); las crates propias pueden seguir con `forbid(unsafe_code)` | También oculta `unsafe` en `libsqlite3-sys`; añade runtime y macros |

**Hechos que inclinan la balanza [V]:**

- `rusqlite` 0.44 y `sqlx` 0.9.1 **no pueden convivir** en el mismo grafo: ambos enlazan `libsqlite3-sys` con `links = "sqlite3"` y sus rangos de versión no se solapan (rusqlite exige `^0.41.0`; sqlx-sqlite `<0.41.0`). Se comprobó con `cargo metadata`: Cargo falla al seleccionar `libsqlite3-sys`.
- `rusqlite_migration` 2.9.0 depende de `rusqlite ^0.43.0`; tampoco resuelve con 0.44.0. Si se elige rusqlite 0.44, el migrador se escribe en la crate (lista ordenada + `PRAGMA user_version`, ver §5).
- La sonda de `cargo metadata` con `runtime-tokio + sqlite + migrate` resolvió 150 paquetes frente a 23 de `rusqlite` + `bundled`. No es una medición de tamaño del APK, pero sí del coste de superficie y de compilación.
- El driver SQLite de `sqlx` no es «SQLite async nativo»: usa un hilo trabajador por conexión y canales. La asincronía la aporta el runtime, no la base de datos.
- Las macros compile-time de `sqlx` exigen `DATABASE_URL` en compilación o un caché offline versionado (`.sqlx`, `cargo sqlx prepare`); encajan mal con un proyecto cuyo esquema nace en migraciones propias y que quiere `cargo build` reproducible sin base de datos de desarrollo.
- Ninguno de los dos evita el compilador C para SQLite embebido: Android/NDK es requisito en ambos. `rusqlite` añade solo `cc`; `sqlx` añade además runtime y macros.

**Decisión recomendada:** `rusqlite` con `bundled`. La ventaja de sqlx (comprobación de SQL en compilación, pool) no resuelve ningún requisito de TiviRust: una sola conexión de escritura, un solo proceso, sin servidor. El precio —un runtime async y macros con estado de compilación— no se justifica y choca con un núcleo sin runtime.

### 1.2 Cifrado: SQLCipher frente a cifrado de campo + Android Keystore

| Dimensión | Cifrado de campo + Keystore (recomendado en el MVP) | SQLCipher (BD completa) + clave envuelta por Keystore |
|---|---|---|
| Qué cifra | Solo las columnas clasificadas como secretas: credenciales, URLs de fuente/EPG y **URL de cada canal** | Todas las páginas, esquema, índices, historial, favoritos, metadatos, WAL y journals |
| Qué queda legible en el fichero | Esquema, nombres de fuente/canal/grupo, `tvg-id`, host saneado, EPG, favoritos, historial, ajustes no secretos y tamaños | Nada salvo tamaño y salt de 16 bytes; patrones de acceso y tamaño aproximado siguen visibles |
| Claves | KEK AES-256-GCM no exportable en Keystore (si el dispositivo lo permite, TEE/StrongBox) envuelve una **DEK** aleatoria de 32 B; Rust cifra los campos con AES-256-GCM | La clave de SQLCipher (cruda de 32 B o passphrase) debe estar en memoria al abrir. No integra Keystore: hay que envolverla igualmente con una KEK de Keystore |
| KDF | No hay KDF: DEK aleatoria protegida por Keystore | Con passphrase: PBKDF2-HMAC-SHA512, 256.000 iteraciones por defecto; con clave cruda, sin KDF |
| Cifrado y autenticación | AES-256-GCM por valor, nonce de 96 bits aleatorio, tag de 128 bits, AAD contextual | AES-256-CBC por página + HMAC-SHA512 por página; IV aleatorio por página; claves de cifrado y MAC separadas |
| Rotación | Nueva DEK + recifrar solo los campos secretos (pocos miles), reenvolver con la KEK; rotar KEK es reenvolver la DEK | `PRAGMA rekey` reescribe **toda** la BD (incluidos 50.000 programas); `sqlcipher_export`/ATTACH para convertir |
| Pérdida de la clave | Se pierden **solo** los campos secretos: el catálogo, favoritos e historial siguen legibles; se pide reingresar credenciales | Se pierde **toda** la BD sin clave: fuentes, canales, EPG, favoritos, historial y ajustes |
| Backups | La BD contiene cifrado de campo; la DEK envuelta no sirve sin la Keystore del dispositivo. Excluir la BD de Auto Backup | La copia SQLCipher sin clave es inservible; excluir la BD de Auto Backup; para export portátil, passphrase o export específico |
| Extracción offline del fichero | Secretos ilegibles; metadata e historial legibles | Toda la BD ilegible (salvo ataque a la clave) |
| Dispositivo perdido/rooteado | Extracción offline: protegida. Con root/OS comprometido la clave se puede **usar** a través de la app; memoria/UI/logs quedan fuera | Igual: también necesita la clave en memoria; no añade protección frente a root |
| Logs y URLs en tránsito | **No protege**: hace falta política de redacción, errores saneados y no registrar URLs completas | **No protege**: SQLCipher no toca logs, memoria, pantalla ni red |
| WAL y temporales | Los campos cifrados van dentro de la BD; el resto (historial) queda en claro también en WAL | WAL/journal cifrados; los temporales de SQLite solo se cifran con `SQLITE_TEMP_STORE=2` (rusqlite con SQLCipher lo fija) |
| Coste de build Android | Bajo: el de SQLite embebido + crates Rust (`aes-gcm`, `getrandom`, `zeroize`); sin C nuevo | Alto: `bundled-sqlcipher-vendored-openssl` compila SQLCipher 4.21.0 + OpenSSL 4.1.0 (Perl, make, NDK) para dos ABI; o SDK Kotlin `sqlcipher-android`, que saca la persistencia de Rust |
| Versión SQLCipher | — | rusqlite 0.44 embebe SQLCipher **4.21.0** (SQLite 3.54.1); la última estable es **4.22.0** (SQLite 3.55.0); existe 5.0.0-rc.1 |
| Licencia | AES-GCM/zeroize/getrandom: Apache-2.0 OR MIT (compatibles) | SQLCipher BSD-3-Clause (compatible); OpenSSL 4.1.0 Apache-2.0; rusqlite MIT |
| Riesgo de omisión | Depende de una lista explícita: una URL olvidada queda en claro; se mitiga con allowlist y test de esquema | Cubre todo automáticamente, incluido lo que se olvide clasificar |

**Lectura recomendada:** la ventaja real de SQLCipher es de **privacidad de metadatos** (historial, favoritos, nombres), no de protección de credenciales: para credenciales aisladas, el cifrado de campo con Keystore ya responde al modelo de amenaza de extracción offline. SQLCipher añade a cambio coste de build y de mantenimiento, una versión por detrás en el camino Rust, rotación pesada y un radio de pérdida de clave que arrasa toda la BD. Se descarta en el MVP y se deja como endurecimiento futuro con ADR propio si el owner decide que el historial debe resistir extracción offline (§7, R-08).

### 1.3 Android Keystore: garantías reales y límites

| Hecho | Detalle | Fuente |
|---|---|---|
| Claves no exportables | El material no entra en el proceso de la app; si el proceso/OS se compromete, el atacante puede **usar** la clave pero no **extraerla**. Puede ligarse a TEE/StrongBox **solo si el hardware lo soporta** para el algoritmo/modo/padding/digest | [Android Keystore system](https://developer.android.com/privacy-and-security/keystore) **[V]** |
| Nivel real | `KeyInfo.getSecurityLevel()` (API 31+): `SOFTWARE`, `TRUSTED_ENVIRONMENT`, `STRONGBOX`. En API 28–30, `isInsideSecureHardware()` (obsoleto). **No se puede afirmar hardware-backed sin medirlo en cada TV** | [KeyInfo](https://developer.android.com/reference/android/security/keystore/KeyInfo), [KeyProperties](https://developer.android.com/reference/android/security/keystore/KeyProperties) **[V]** |
| StrongBox | Opcional: `FEATURE_STRONGBOX_KEYSTORE`; `setIsStrongBoxBacked(true)` puede lanzar `StrongBoxUnavailableException`; hay que reintentar sin él. Es más lento y con menos concurrencia | [Android Keystore system](https://developer.android.com/privacy-and-security/keystore) **[V]** |
| Autenticación de usuario | `setUserAuthenticationRequired(true)` exige PIN/patrón/biometría. Por defecto, **por uso** (`timeout=0`): inviable para refrescos y reproducción desatendida. La invalidación por cambio de bloqueo/biometría es irreversible | [KeyGenParameterSpec.Builder](https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder) **[V]** |
| `setUnlockedDeviceRequired` | API 28, pero la documentación advierte de **bugs en Android 12–14** (sin bloqueo seguro no se puede generar/usar; al quitar el bloqueo se borran; biometría débil no reautoriza) y recomienda usarlo **solo en Android 15+**. En Android ≤11 ni siquiera restringe cifrado simétrico | [KeyGenParameterSpec.Builder](https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder) **[V]** |
| IV | Con `setRandomizedEncryptionRequired(true)` (por defecto) el sistema genera el IV y el llamante no puede aportarlo; se lee con `Cipher.getIV()` | [KeyGenParameterSpec.Builder](https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder) **[V]** |
| Límites de tamaño | No hay límite documentado en las referencias de `KeyGenParameterSpec`/`KeyInfo`; la guía solo advierte del coste. El diseño envuelve una DEK de 32 B, no campos grandes. Límite empírico real: **[NV]** | [Android Keystore system](https://developer.android.com/privacy-and-security/keystore) **[V]** ausencia; límite **[NV]** |
| Desinstalación y reset | AOSP documenta `clear_ns` al desinstalar apps y `reset` en restablecimiento de fábrica; las claves de la app desaparecen. «Borrar datos» (`pm clear`): **[NV]** | [AOSP Keystore](https://source.android.com/docs/security/features/keystore) **[V]** |
| Auto Backup | Por defecto incluye `shared_prefs`, ficheros internos y **bases de datos** (`getDatabasePath`); excluye `cache`, `code_cache` y `no_backup`; límite 25 MB. Las claves de Keystore no se respaldan (material no exportable; inferido de ambas documentaciones). Un backup restaurado en otra TV previsiblemente no puede descifrar (inferido; probar en dispositivo) | [Auto Backup](https://developer.android.com/identity/data/autobackup) **[V]** + inferencia **[I]** |
| `allowBackup=false` | En Android 12+ algunos OEM permiten transferencia D2D aunque esté a `false`; hay que combinar `dataExtractionRules` (API 31+) y `fullBackupContent` (≤30) | [Auto Backup](https://developer.android.com/identity/data/autobackup), [comportamiento Android 12](https://developer.android.com/about/versions/12/behavior-changes-12) **[V]** |

**Consecuencia para el diseño:** el Keystore es la mejor raíz de confianza disponible en Android para una clave no exportable, pero **no** es una caja fuerte universal. El ADR no debe prometer hardware-backed, ni que root no pueda usar la clave, ni que `setUnlockedDeviceRequired` o la autenticación por uso protejan la reproducción desatendida. No se usa `setUnlockedDeviceRequired` en el MVP; si se evalúa, solo en Android 15+ con pruebas.

### 1.4 Dependencias de cifrado y utilidades (candidatas)

| Crate | Versión (fecha) | Licencia | Papel | Notas |
|---|---|---|---|---|
| `aes-gcm` | 0.11.1 (2026-08-21) | Apache-2.0 OR MIT | AES-256-GCM de campo | RustCrypto; activo; `RUSTSEC-2023-0096` solo afecta 0.10.0–0.10.2. API 0.11 cambió respecto a 0.10 |
| `getrandom` | 0.4.4 (2026-12-07) | MIT OR Apache-2.0 | DEK y nonces | CSPRNG del SO; `getrandom::fill` |
| `zeroize` | 1.9.2 (2026-11-17) | Apache-2.0 OR MIT | Borrado de DEK y buffers | Best effort; no garantiza copias del allocator/kernel |
| `secrecy` | 0.10.3 (2024-10-09) | Apache-2.0 OR MIT | `SecretBox` con `Debug` redactado | Sin release desde 2024-10; repo activo; `SecretString` ya no existe en 0.10 (es `SecretBox`) |
| `chacha20poly1305` | 0.11.0 (2026-06-28) | Apache-2.0 OR MIT | Alternativa AEAD | No necesaria si se usa AES-GCM; sin avisos RustSec |
| `rusqlite_migration` | 2.9.0 (2026-11-23) | Apache-2.0 | Migraciones | **No compatible** con rusqlite 0.44 (pide ^0.43.0); se recomienda migrador propio |

No se propone `openssl-src` (solo lo arrastraría SQLCipher vendored). Cualquier dependencia que entre en Fase 1 se fijará en `Cargo.lock`, pasará `cargo deny`/auditoría y revisión de licencia; aquí solo se documenta la evidencia.

### 1.5 Avisos de seguridad relevantes (RustSec/CVE, consulta 2026-12-24)

| Aviso | Afecta a | Corregido en | Versiones candidatas |
|---|---|---|---|
| `RUSTSEC-2026-0459` / CVE-2026-119375 (memory exposure) | `libsqlite3-sys` 0.6.0–0.38.2 con SQLite embebido 3.13.0–3.53.2 | ≥0.39.0 (SQLite 3.54.0) | rusqlite 0.44 → 0.41.0; sqlx 0.9.1 → 0.40.0: **no afectados** |
| `RUSTSEC-2026-0502` (mismo CVE) | `sqlcipher-src` 419.0.3–419.0.6 y `libsqlite3-sys` 0.39.x | `sqlcipher-src` ≥420.0.0; `libsqlite3-sys` ≥0.40.0 | pin de rusqlite 0.44 usa `sqlcipher-src =421.0.0`: no afectado, pero **no usar pins antiguos** |
| SQLite 3.54.0 (2026-10-09) | 10 CVE (CVE-2026-119371…119379, CVE-2026-119591) | 3.54.0 | SQLite 3.54.1 / 3.55.0 incluidas |
| SQLCipher 4.22.0 | recomienda actualizar por las correcciones de SQLite 3.55.0 | 4.22.0 | rusqlite `bundled-sqlcipher` embebe 4.21.0 (SQLite 3.54.1): un minor por detrás |
| `RUSTSEC-2024-0363` | `sqlx` ≤0.8.0 (protocolo binario, no SQLite) | ≥0.8.1 | sqlx 0.9.1 no afectado |
| `RUSTSEC-2023-0096` | `aes-gcm` 0.10.0–0.10.2 | ≥0.10.3 | 0.11.1 no afectado |

**No verificado:** no se ejecutó `cargo audit`/`cargo deny`; los avisos se leyeron en [RustSec/advisory-db](https://github.com/RustSec/advisory-db). No se revisaron CVE vigentes de OpenSSL 4.1.0 ni auditorías independientes de `aes-gcm`/`zeroize`/`secrecy`; «sin aviso RustSec» no equivale a auditoría. Antes de release: `cargo deny`, SBOM y revisión de avisos (AG-006/AG-011 futuros).

### 1.6 Lo que no se verificó

- Ningún build Android/NDK (`cargo ndk`, Gradle): ni `rusqlite` `bundled`, ni `bundled-sqlcipher-vendored-openssl`, ni `sqlx-sqlite`; no hay targets Android instalados en la máquina y el NDK del host no se probó. La afirmación «compila con NDK» es **[I]** a partir de `cc`/`cargo-ndk`/`openssl-src`, no un resultado.
- No se compiló ni ejecutó SQLite, SQLCipher, `rusqlite` ni `sqlx`; las pruebas de conflicto fueron `cargo metadata` (resolución), no compilación.
- Rendimiento real de ninguno de los dos motores ni de SQLCipher; no hay mediciones de apertura, importación, guías ni tamaño de APK/BD.
- Keystore en TV real: nivel de seguridad (`SOFTWARE`/TEE/StrongBox), `StrongBoxUnavailableException`, comportamiento de `setUnlockedDeviceRequired`, «clear data», efecto de actualizaciones de app y backup/D2D del fabricante.
- Auto Backup/D2D en Android TV y OEM concretos; que las claves no viajen en el backup es inferencia de la documentación.
- `sqlx`: no se compilaron las macros ni el modo offline, ni se ejecutó `sqlx::migrate!`.
- Avisos de `openssl-src`/OpenSSL 4.1.0; `cargo audit`/`cargo deny`.

## 2. Cifrado de campo, activos y controles

### 2.1 Activos y adversarios

| Activo | Dónde vive | Por qué importa |
|---|---|---|
| A-01 Credenciales Xtream (usuario/contraseña) | Sobres cifrados; memoria; peticiones | Acceso a la cuenta del usuario |
| A-02 URL de fuente M3U / EPG con usuario, contraseña o token | Sobres cifrados; memoria; logs si se descuida | Puede contener la credencial completa |
| A-03 URL de stream, logo e icono EPG | Sobres cifrados; memoria; Media3/UI | En M3U cada URL de canal puede llevar token; los logos también pueden llevar query |
| A-04 Historial, favoritos, ajustes | Tablas en claro dentro del sandbox | Hábitos de visionado e intereses; privacidad |
| A-05 Nombres de fuente/canal, grupos, `tvg-id`, EPG | Tablas en claro | Metadatos de proveedor y catálogo |
| A-06 Integridad de la BD y asignaciones EPG | Fichero SQLite (+ WAL/SHM) | Manipulación = canales/EPG falsos o pérdida |
| A-07 Claves: KEK, DEK y clave de huella | Keystore; `crypto_keys` (material envuelto); memoria | Su robo permitiría descifrar los secretos |
| A-08 Backups / exportaciones | Auto Backup, D2D, ficheros | Copia fuera del sandbox |
| A-09 Logs, errores, capturas, portapapeles, notificaciones | logcat, bug reports, UI | Fuga accidental frecuente y trivial |

| Escenario | Con cifrado de campo + Keystore | Límite real |
|---|---|---|
| Copia offline del fichero (dispositivo perdido, backup, extracción) | Credenciales y URLs ilegibles; esquema, catálogo, favoritos e historial legibles | Metadata e historial: ver R-08; FBE/bloqueo del dispositivo es el control primario |
| Backup restaurado en otra TV | Los sobres no se descifran previsiblemente: la Keystore no viaja (inferido de la documentación; pendiente de probar en dispositivo); se pide reingreso | Hay que excluir la BD del backup y diseñar el flujo de reingreso |
| App maliciosa sin root | Sandbox y Keystore ya la bloquean; el cifrado no añade defensa | Depende de no exportar componentes ni filtrar por portapapeles/capturas |
| Root / OS comprometido / dispositivo desbloqueado | La KEK no se puede extraer, pero la app puede usarla y el DEK está en memoria; el atacante puede leer UI/memoria/ficheros | **Fuera del modelo**; sin anti-tamper. La documentación de Android dice que un OS comprometido puede *usar* las claves, no extraerlas |
| Logs, errores, crash reports, capturas | No los protege el cifrado; depende de redacción, UI y ausencia de crash SDK | Asumir que logcat y bug reports pueden acabar en manos ajenas |
| Red / proveedor | No los protege el cifrado; TLS protege el tránsito frente a terceros, no frente al proveedor | El proveedor ve credenciales, IP y hábitos por diseño; DNS/SNI son visibles |
| Cadena de suministro / dependencia comprometida | El cifrado no protege de un binario que exfiltra | Lockfile, auditoría, SBOM y mínimo de dependencias |
| Bug de la app (URL en un log, SQL inyectado, backup mal configurado) | El cifrado no arregla el log ni la inyección; un campo olvidado queda en claro | Pruebas de redacción, consultas parametrizadas, allowlist de columnas y test de esquema |
| Pérdida/invalidación de la clave | Se pierden solo los campos cifrados; catálogo, favoritos e historial siguen legibles; se pide reintroducir credenciales | No debe haber fallback a texto claro, ni borrado de la BD, ni bucle de crash |
| Rollback o borrado de filas | AEAD por campo detecta el valor alterado, no evita borrar filas ni sustituir el fichero por una copia válida antigua | Riesgo residual aceptado del modelo de amenaza del MVP (Q1–Q2); sin control adicional (R-18) |

### 2.2 Claro frente a cifrado

| Dato | Tratamiento | Motivo |
|---|---|---|
| URL completa de fuente M3U / base Xtream | **Cifrado** (`source.url`) | Puede llevar usuario/contraseña/token |
| Usuario y contraseña Xtream | **Cifrado** (`source.username`, `source.password`) | Credenciales |
| URL de EPG (XMLTV, con posibles tokens) | **Cifrado** (`epg_source.url`) | URL de proveedor |
| URL de stream de cada canal | **Cifrado** (`channel.stream_url`) | Suele llevar usuario/contraseña/stream_id/token; también la derivada de Xtream, que se persiste cifrada |
| URL de logo del canal y de icono EPG | **Cifrado** (`channel.logo_url`, `epg_channel.icon_url`) | URL de proveedor; por defecto se trata como secreta |
| Host saneado (`host[:port]`, sin esquema) | Claro (`display_host`, con `CHECK` sin `@ / ? #`) | Identificar la fuente sin filtrar esquema/ruta/query/userinfo |
| Nombre de fuente, `kind`, flags | Claro | Configuración; no es credencial |
| `tvg-id`, `stream_key` (p. ej. `stream_id` Xtream), `name`, `group`, `ordinal` | Claro | Metadatos necesarios para listar, agrupar y emparejar |
| Huella de URL (32 B) | Claro, **HMAC-SHA-256 con clave** | Solo permite igualdad; sin la clave no se puede confirmar una URL candidata |
| Títulos, descripciones, categorías EPG; `epg_id` | Claro | Contenido de guía; debe consultarse sin descifrar 50 000 filas |
| Favoritos, historial, ajustes | Claro en el sandbox | Preferencias; el MVP no las cifra (R-08). `settings` nunca guarda tokens |
| Contadores, ETag/Last-Modified, códigos de error | Claro | Diagnóstico; `error_code` es categoría cerrada, nunca mensaje crudo con URL |
| `crypto_keys.wrapped_material`, alias de Keystore | Envuelto por Keystore | La DEK/clave de huella nunca se guarda en claro |

**Regla de oro:** ninguna columna **dedicada** a URL, usuario, contraseña o token se guarda en claro: se referencian sobres con `*_secret_id`. Los textos libres del proveedor (títulos/descripciones EPG, `extra_json`) no se usan como almacén de URLs: `extra_json` se valida contra una allowlist de claves sin URLs y cualquier URL incidental dentro de un texto libre se documenta como límite (no se cifra). Cualquier campo secreto nuevo añade un `purpose` y una FK a `secret_envelopes`. Un test de esquema revisa que las columnas sospechosas (`*url*`, `*token*`, `*password*`, `*secret*`...) solo sean `*_secret_id` o las saneadas permitidas, y otro escanea el fichero SQLite, el WAL y el backup buscando marcadores sintéticos elegidos para no aparecer en textos libres.

### 2.3 Sobre cifrado y AAD

- **Suite:** AES-256-GCM (crate `aes-gcm` 0.11.1) para los campos; HMAC-SHA-256 con clave para la huella de URL; CSPRNG del sistema (`getrandom`).
- **Sobre lógico v1** = `envelope_version=1`, `key_id`, `purpose`, `nonce` (96 bits aleatorios), `ciphertext = ct ‖ tag` (tag de 128 bits). Columnas en `secret_envelopes`; índice único `(key_id, nonce)` como red contra reutilización accidental. Cualquier actualización de un campo genera nonce nuevo.
- **AAD:** `tivirust.secret.v1\0<purpose>\0<tabla_propietaria>\0<id_propietario>\0<campo>`. Liga el sobre a su propósito y a su fila; copiar el ciphertext a otra fila o cambiar el `purpose` hace fallar la autenticación. No se guarda: se deriva. El `id` del propietario se reserva antes del alta (contador en `meta` para `sources`/`channels`; `MAX(id)+1` bajo `BEGIN IMMEDIATE` para el resto), se crea el sobre con la AAD que ya incluye ese id y después se inserta la fila con id explícito. Así no hay hueco para un sobre con AAD de otro propietario; las actualizaciones conservan el id y la AAD.
- **Huella de URL:** `HMAC-SHA-256(clave_fingerprint, URL_exacta_del_stream)`. No se canonicaliza la URL en v1: cualquier cambio de URL cuenta como URL nueva y se empareja por otras señales. Un SHA-256 desnudo permitiría confirmar por diccionario una URL secreta si se filtra la BD; por eso se usa HMAC con clave de dispositivo. Consecuencia: sin la clave de huella no hay emparejamiento; el refresco falla antes de tocar datos (no hay emparejamiento parcial).
- **No se cifra la huella:** es un MAC de 32 B, no permite recuperar la URL sin fuerza bruta con la clave.

### 2.4 Claves, Keystore, rotación y pérdida

- **Jerarquía:** una KEK AES-256-GCM no exportable en Android Keystore (alias versionado, p. ej. `tivirust.kek.v1`) envuelve dos claves aleatorias de 32 B generadas en el dispositivo: `env-N` (cifrado de campos) y `fp-N` (huella HMAC). Ambas se guardan solo envueltas en `crypto_keys.wrapped_material`, con `keystore_alias` y `algorithm`; la KEK nunca sale de Keystore y el material en claro solo existe en memoria mientras la app está abierta.
- **Parámetros Keystore:** AES/GCM, 256 bits, `setRandomizedEncryptionRequired(true)` (el IV lo genera el sistema y se lee con `Cipher.getIV()`), sin `setUserAuthenticationRequired` (refrescos y reproducción desatendidos). `setUnlockedDeviceRequired` **no se usa** en Android 9–15: la referencia oficial documenta bugs en Android 12–14 y recomienda solo Android 15+. StrongBox: se intenta si `FEATURE_STRONGBOX_KEYSTORE` está presente y se captura `StrongBoxUnavailableException`; si no, TEE o software. Se consulta `KeyInfo.getSecurityLevel()` (API 31+) o `isInsideSecureHardware()` (28–30) y se registra el nivel real como diagnóstico no sensible; **no se afirma hardware-backed**.
- **Envoltura:** `wrapped_material` es un blob opaco para SQLite definido por el host (versión, IV, ciphertext+tag); la AAD de la envoltura liga `key_id` y propósito. `crypto_keys.usage` (`envelope`/`fingerprint`) y el alias no son secretos.
- **Rotación de DEK:** dentro de una transacción se retira la clave anterior (`state='retired'`) y se crea la nueva `active` —el índice único parcial solo admite una activa por uso, así que ese orden importa—, se recifran todos los sobres con la clave nueva (nonce nuevo) y se actualiza `key_id`. Si se hace por lotes, los sobres viejos siguen siendo válidos con la clave retirada hasta terminar; solo se borra la clave antigua cuando no queda ningún sobre que la use. Rotar la KEK es generar un alias nuevo, reenvolver las claves y retirar el alias viejo. Rotar `fp-N` recalcula `channels.url_fingerprint` desde las URLs actuales descifradas, en una transacción, actualiza `meta('identity.fingerprint_key_id')` y **descarta los alias `channel_aliases(kind='url_fp')`**: representan URLs históricas que ya no se guardan y no se pueden recalcular; los alias `tvg_id` y `name_group` se conservan. Si una URL actual no se puede descifrar, se aborta sin dejar huellas mezcladas.
- **Clave ausente o inválida:** errores tipados (`KeyUnavailable`, `DecryptFailed`, `KeyIdUnknown`), nunca pánico, nunca fallback a texto claro, nunca borrar la BD. Los datos no secretos siguen legibles; la UI marca las fuentes como «requieren credenciales» y pide reintroducirlas. Si el usuario reintroduce, se crea clave nueva si hace falta y se recifra. Un backup restaurado en otro dispositivo o una desinstalación/restauración sin Keystore caen en este flujo (inferido de la documentación en el caso de backup/D2D; probar en dispositivo).
- **`zeroize`/`secrecy`:** reducen la exposición (borrado de DEK y buffers, `Debug` redactado); no son garantía ante volcados, allocator, FFI, Media3 o kernel. La DEK vive en memoria mientras la conexión está abierta; no se persiste en claro ni se loguea.

### 2.5 Backups, logs y URLs

- **Auto Backup / D2D:** `android:allowBackup="false"` **más** `android:dataExtractionRules` (API 31+) y `android:fullBackupContent` (API ≤30) excluyendo la BD, preferencias, copias y todo fichero con secretos o material envuelto. En Android 12+ algunos OEM permiten D2D aunque `allowBackup=false`; no basta una sola bandera. Copias de migración y temporales van en `getNoBackupFilesDir()`; se conserva la última copia verificada de migración (política en §5.2) y el resto se borra. El MVP no ofrece backup: un backup local con credenciales (Fase 2) requerirá passphrase propia y un formato versionado; nunca se exporta la KEK de Keystore.
- **Logs y errores:** nunca URL completa, usuario, contraseña, token, query ni path con credenciales en `tracing`, `println!`, `Log.d`, `Exception.message`, `Display`/`Debug` ni notificaciones. Tipos con `Debug`/`Display` redactado (`secrecy::SecretBox` o envoltorio propio) y un `DisplayOrigin` (solo scheme+host) para UI y logs; errores de red y de SQLite mapeados a códigos propios sin URL ni parámetros; sin crash reporting de terceros; sin `tracing` de parámetros; SQL siempre parametrizado y nunca registrado con valores. Pruebas de captura de log y de `Debug`/`Display` con secretos sintéticos (incluida su forma URL-encoded).
- **UI y red:** contraseñas enmascaradas, sin «copiar URL completa»; `FLAG_SECURE` en diálogos que muestran secretos (no es garantía frente a cámara/hombro); HTTPS con validación de certificado y host, sin cleartext ni `trust-all`; sin pinning para proveedores arbitrarios; revisar redirecciones para no reenviar credenciales a otro host; nunca se registra la URL destino. El proveedor y la red no quedan fuera del modelo: el proveedor ve lo necesario para reproducir y no hay anonimato.
- **Retención y borrado (aceptado, Q4, DAT-04):** «borrar historial», «borrar todos los datos» (BD, preferencias, alias de Keystore, copias) y borrado en cascada al eliminar una fuente con confirmación; historial sin TTL automático en v1 salvo acción del usuario; tombstones 90 días solo si no tienen favorito ni historial (los que tienen favorito o historial se mantienen vivos). Borrar filas de SQLite no garantiza sanitización física de la flash.

### 2.6 Afirmaciones que este ADR no hace

- No dice que el cifrado sea «irrompible» ni que proteja memoria, pantalla, logs, red o un dispositivo rooteado.
- No dice que Android Keystore sea siempre hardware-backed ni que StrongBox esté disponible; no promete `setUnlockedDeviceRequired`.
- No dice que SQLCipher proteja logs o URLs en tránsito, ni que sea GPL-incompatible: la edición community es BSD-3-Clause.
- No dice que «sin telemetría» haya anonimato: el proveedor y la red ven lo necesario; DNS/SNI e IP son visibles.
- No dice que `zeroize` borre toda copia en memoria ni que `debuggable=false` bloquee a root/ADB.
- No dice que Auto Backup esté desactivado por una sola bandera ni que esté siempre disponible en Android TV.
- No dice que el cifrado de campo proteja toda la BD: solo los campos clasificados como secretos; el historial y los metadatos quedan en claro en el MVP.
- No dice que los textos libres del proveedor (títulos/descripciones EPG, `extra_json`) estén cifrados o saneados: se tratan como contenido y no como almacén de URLs; `extra_json` admite solo una allowlist de claves.

## 3. Esquema SQLite v1 de referencia

El DDL siguiente es la referencia completa del esquema v1 aceptado en el ADR-0006; la implementación de Fase 1 puede ajustar nombres o detalles con migraciones nuevas, no editando migraciones publicadas. Requiere SQLite ≥ 3.38 (`STRICT` y `json_valid`; el `bundled` de rusqlite 0.44 trae 3.55.0) y no depende del driver. `schema_migrations` es el bootstrap del runner: se crea antes de aplicar la migración 1 y no forma parte de su SQL; el bloque representa el esquema resultante.

**Validación ejecutada:** este bloque se ejecutó en una base temporal con `sqlite3` 3.54.0 de escritorio (2026-12-24): `PRAGMA integrity_check` → `ok`, `PRAGMA foreign_key_check` sin filas, 18 tablas y 7 propósitos insertados. Es una validación sintáctica/estructural, **no** una medición de rendimiento ni una prueba Android. La ola 2 añade la ejecución con `rusqlite` `bundled` en un crate aislado y datos sintéticos (§9); si el DDL del spike difiere en algún detalle de esta referencia, se indica en §9 y no se considera una migración publicada.

```sql
-- =====================================================================
-- TiviRust · esquema SQLite v1 (propuesta AG-007)
-- Requiere SQLite >= 3.38 (STRICT + json_valid). Fechas: epoch UTC (s).
-- PRAGMA application_id = 0x54565253; PRAGMA user_version = 1;
-- =====================================================================

-- Bootstrap del runner (se crea si no existe antes de migrar; no es la migración 1)
CREATE TABLE schema_migrations (
    version        INTEGER PRIMARY KEY NOT NULL CHECK (version >= 1),
    name           TEXT NOT NULL CHECK (length(trim(name)) > 0),
    checksum       TEXT NOT NULL CHECK (length(checksum) = 64), -- sha256 hex del SQL inmutable
    applied_at_utc INTEGER NOT NULL,
    app_version    TEXT NOT NULL
) STRICT;

-- Metadatos internos NO secretos (identity.version, identity.fingerprint_key_id, ...)
CREATE TABLE meta (
    key   TEXT PRIMARY KEY NOT NULL CHECK (length(key) BETWEEN 1 AND 128),
    value TEXT NOT NULL
) STRICT;

-- Metadatos de clave. El material en claro NUNCA se guarda aquí.
CREATE TABLE crypto_keys (
    key_id           TEXT PRIMARY KEY NOT NULL CHECK (length(key_id) BETWEEN 1 AND 64),
    usage            TEXT NOT NULL CHECK (usage IN ('envelope','fingerprint')),
    algorithm        TEXT NOT NULL CHECK (length(algorithm) BETWEEN 1 AND 64),
    state            TEXT NOT NULL CHECK (state IN ('active','retired')),
    keystore_alias   TEXT CHECK (keystore_alias IS NULL OR length(keystore_alias) BETWEEN 1 AND 255),
    wrapped_material BLOB,  -- clave de 32 B envuelta por Keystore; formato del host; NULL si no aplica
    created_at_utc   INTEGER NOT NULL,
    retired_at_utc   INTEGER,
    CHECK (state = 'active' OR retired_at_utc IS NOT NULL),
    CHECK (retired_at_utc IS NULL OR retired_at_utc >= created_at_utc)
) STRICT;

CREATE UNIQUE INDEX crypto_keys_one_active_per_usage
    ON crypto_keys (usage) WHERE state = 'active';

-- Catálogo de propósitos de sobre admitidos por la app (añadir uno = INSERT en migración)
CREATE TABLE secret_purposes (
    purpose TEXT PRIMARY KEY NOT NULL CHECK (length(purpose) BETWEEN 1 AND 64)
) STRICT;

INSERT INTO secret_purposes (purpose) VALUES
    ('source.url'), ('source.username'), ('source.password'),
    ('epg_source.url'), ('channel.stream_url'), ('channel.logo_url'),
    ('epg_channel.icon_url');

-- Sobres cifrados a nivel de campo: ciphertext = ciphertexto || tag (p. ej. AES-256-GCM, tag 16 B)
CREATE TABLE secret_envelopes (
    id               INTEGER PRIMARY KEY NOT NULL,
    purpose          TEXT NOT NULL REFERENCES secret_purposes(purpose) ON DELETE RESTRICT,
    envelope_version INTEGER NOT NULL CHECK (envelope_version = 1),
    key_id           TEXT NOT NULL REFERENCES crypto_keys(key_id) ON DELETE RESTRICT,
    nonce            BLOB NOT NULL CHECK (length(nonce) BETWEEN 12 AND 24),
    ciphertext       BLOB NOT NULL CHECK (length(ciphertext) >= 16),
    created_at_utc   INTEGER NOT NULL,
    updated_at_utc   INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc)
) STRICT;

CREATE UNIQUE INDEX secret_envelopes_nonce_uq ON secret_envelopes (key_id, nonce); -- guarda contra reutilización accidental
CREATE INDEX secret_envelopes_by_key ON secret_envelopes (key_id);

-- Fuentes (playlists M3U o Xtream). usuario/contraseña solo para Xtream.
CREATE TABLE sources (
    id                  INTEGER PRIMARY KEY NOT NULL,
    kind                TEXT NOT NULL CHECK (kind IN ('m3u','xtream')),
    name                TEXT NOT NULL CHECK (length(trim(name)) > 0),
    enabled             INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
    url_secret_id       INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    username_secret_id  INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    password_secret_id  INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    display_host        TEXT CHECK (display_host IS NULL OR (
                            length(display_host) BETWEEN 1 AND 255
                            AND instr(display_host, '@') = 0
                            AND instr(display_host, '/') = 0
                            AND instr(display_host, '?') = 0
                            AND instr(display_host, '#') = 0)),
    etag                TEXT,
    last_modified       TEXT,
    last_attempt_at_utc INTEGER,
    last_ok_at_utc      INTEGER,
    last_error_code     TEXT CHECK (last_error_code IS NULL OR length(last_error_code) BETWEEN 1 AND 64),
    created_at_utc      INTEGER NOT NULL,
    updated_at_utc      INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc),
    CHECK (kind <> 'xtream' OR (username_secret_id IS NOT NULL AND password_secret_id IS NOT NULL)),
    CHECK (kind <> 'm3u' OR (username_secret_id IS NULL AND password_secret_id IS NULL)),
    CHECK (last_ok_at_utc IS NULL OR last_attempt_at_utc IS NOT NULL)
) STRICT;

-- Fuentes EPG (XMLTV). v1 solo XMLTV remoto; otros formatos/fuentes locales = migración.
CREATE TABLE epg_sources (
    id                  INTEGER PRIMARY KEY NOT NULL,
    name                TEXT NOT NULL CHECK (length(trim(name)) > 0),
    enabled             INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
    url_secret_id       INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    display_host        TEXT CHECK (display_host IS NULL OR (
                            length(display_host) BETWEEN 1 AND 255
                            AND instr(display_host, '@') = 0
                            AND instr(display_host, '/') = 0
                            AND instr(display_host, '?') = 0
                            AND instr(display_host, '#') = 0)),
    etag                TEXT,
    last_modified       TEXT,
    last_attempt_at_utc INTEGER,
    last_ok_at_utc      INTEGER,
    last_error_code     TEXT CHECK (last_error_code IS NULL OR length(last_error_code) BETWEEN 1 AND 64),
    created_at_utc      INTEGER NOT NULL,
    updated_at_utc      INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc),
    CHECK (last_ok_at_utc IS NULL OR last_attempt_at_utc IS NOT NULL)
) STRICT;

-- Historial de intentos de refresco (canales o EPG; exactamente uno de los dos FKs).
-- outcome NULL = en curso; al arrancar, un run NULL se marca 'interrupted'.
CREATE TABLE refresh_runs (
    id                   INTEGER PRIMARY KEY NOT NULL,
    source_id            INTEGER REFERENCES sources(id) ON DELETE CASCADE,
    epg_source_id        INTEGER REFERENCES epg_sources(id) ON DELETE CASCADE,
    trigger_kind         TEXT NOT NULL CHECK (trigger_kind IN ('manual','scheduled','startup','import')),
    started_at_utc       INTEGER NOT NULL,
    finished_at_utc      INTEGER,
    outcome              TEXT CHECK (outcome IS NULL OR outcome IN ('ok','failed','cancelled','interrupted')),
    http_status          INTEGER CHECK (http_status IS NULL OR http_status BETWEEN 100 AND 599),
    error_code           TEXT CHECK (error_code IS NULL OR length(error_code) BETWEEN 1 AND 64),
    channels_seen        INTEGER NOT NULL DEFAULT 0 CHECK (channels_seen >= 0),
    channels_created     INTEGER NOT NULL DEFAULT 0 CHECK (channels_created >= 0),
    channels_updated     INTEGER NOT NULL DEFAULT 0 CHECK (channels_updated >= 0),
    channels_revived     INTEGER NOT NULL DEFAULT 0 CHECK (channels_revived >= 0),
    channels_removed     INTEGER NOT NULL DEFAULT 0 CHECK (channels_removed >= 0),
    programs_seen        INTEGER NOT NULL DEFAULT 0 CHECK (programs_seen >= 0),
    programs_written     INTEGER NOT NULL DEFAULT 0 CHECK (programs_written >= 0),
    CHECK ((source_id IS NOT NULL) + (epg_source_id IS NOT NULL) = 1),
    CHECK (finished_at_utc IS NULL OR finished_at_utc >= started_at_utc),
    CHECK (outcome IS NULL OR finished_at_utc IS NOT NULL)
) STRICT;

CREATE INDEX refresh_runs_by_source ON refresh_runs (source_id, started_at_utc DESC);
CREATE INDEX refresh_runs_by_epg_source ON refresh_runs (epg_source_id, started_at_utc DESC);

-- Grupos por fuente. name_key = normalización de name; identidad de grupo = (source_id, name_key).
CREATE TABLE groups (
    id                INTEGER PRIMARY KEY NOT NULL,
    source_id         INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    name              TEXT NOT NULL CHECK (length(trim(name)) > 0),
    name_key          TEXT NOT NULL CHECK (length(name_key) > 0),
    sort_order        INTEGER NOT NULL DEFAULT 0,
    first_seen_at_utc INTEGER NOT NULL,
    last_seen_at_utc  INTEGER NOT NULL,
    UNIQUE (source_id, name_key)
) STRICT;

-- Canales. id = identidad estable (sobrevive a renombrados). Señales actuales desnormalizadas
-- para el emparejamiento; group_key = '' significa "sin grupo".
CREATE TABLE channels (
    id                   INTEGER PRIMARY KEY NOT NULL,
    source_id            INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    group_id             INTEGER REFERENCES groups(id) ON DELETE SET NULL,
    group_key            TEXT NOT NULL DEFAULT '',
    name                 TEXT NOT NULL CHECK (length(trim(name)) > 0),
    name_key             TEXT NOT NULL CHECK (length(name_key) > 0),
    tvg_id               TEXT CHECK (tvg_id IS NULL OR length(trim(tvg_id)) > 0),
    stream_key           TEXT CHECK (stream_key IS NULL OR length(trim(stream_key)) > 0),
    url_fingerprint      BLOB NOT NULL CHECK (length(url_fingerprint) = 32), -- HMAC-SHA-256
    ordinal              INTEGER NOT NULL CHECK (ordinal >= 0),
    stream_url_secret_id INTEGER NOT NULL REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    logo_url_secret_id   INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    first_seen_at_utc    INTEGER NOT NULL,
    last_seen_at_utc     INTEGER NOT NULL,
    removed_at_utc       INTEGER,          -- NULL = activo; fecha = tombstone
    last_seen_refresh_id INTEGER REFERENCES refresh_runs(id) ON DELETE SET NULL,
    CHECK (removed_at_utc IS NULL OR removed_at_utc >= first_seen_at_utc),
    CHECK (last_seen_at_utc >= first_seen_at_utc)
) STRICT;

CREATE UNIQUE INDEX channels_stream_key_uq
    ON channels (source_id, stream_key) WHERE stream_key IS NOT NULL AND removed_at_utc IS NULL;
CREATE INDEX channels_active_order
    ON channels (source_id, ordinal) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_active_by_group
    ON channels (group_id, ordinal) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_active_by_name
    ON channels (source_id, name_key) WHERE removed_at_utc IS NULL;
CREATE INDEX channels_by_source_all ON channels (source_id, removed_at_utc, ordinal);
CREATE INDEX channels_by_tvg_id ON channels (source_id, tvg_id) WHERE tvg_id IS NOT NULL;
CREATE INDEX channels_by_url_fp ON channels (source_id, url_fingerprint);
CREATE INDEX channels_by_last_seen_refresh ON channels (last_seen_refresh_id);

-- Alias históricos de señales (para cambios encadenados o reversiones).
-- value: tvg_id = bytes UTF-8; name_group = name_key || 0x1F || group_key; url_fp = 32 B.
CREATE TABLE channel_aliases (
    channel_id        INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    kind              TEXT NOT NULL CHECK (kind IN ('tvg_id','name_group','url_fp')),
    value             BLOB NOT NULL CHECK (length(value) > 0),
    first_seen_at_utc INTEGER NOT NULL,
    last_seen_at_utc  INTEGER NOT NULL,
    PRIMARY KEY (channel_id, kind, value),
    CHECK (last_seen_at_utc >= first_seen_at_utc)
) STRICT;

CREATE INDEX channel_aliases_lookup ON channel_aliases (kind, value);

-- Asignación fuente ↔ fuente EPG (n:m, con prioridad; menor = antes).
CREATE TABLE source_epg_sources (
    source_id      INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    epg_source_id  INTEGER NOT NULL REFERENCES epg_sources(id) ON DELETE CASCADE,
    priority       INTEGER NOT NULL DEFAULT 0,
    created_at_utc INTEGER NOT NULL,
    PRIMARY KEY (source_id, epg_source_id)
) STRICT;

CREATE INDEX source_epg_sources_by_epg ON source_epg_sources (epg_source_id);

-- Canales EPG (<channel id="...">), únicos por fuente EPG. Se hace upsert por (epg_source_id, epg_id).
CREATE TABLE epg_channels (
    id                 INTEGER PRIMARY KEY NOT NULL,
    epg_source_id      INTEGER NOT NULL REFERENCES epg_sources(id) ON DELETE CASCADE,
    epg_id             TEXT NOT NULL CHECK (length(trim(epg_id)) > 0),
    display_name       TEXT CHECK (display_name IS NULL OR length(trim(display_name)) > 0),
    display_name_key   TEXT,
    icon_url_secret_id INTEGER REFERENCES secret_envelopes(id) ON DELETE RESTRICT,
    first_seen_at_utc  INTEGER NOT NULL,
    last_seen_at_utc   INTEGER NOT NULL,
    UNIQUE (epg_source_id, epg_id)
) STRICT;

CREATE INDEX epg_channels_by_name ON epg_channels (epg_source_id, display_name_key);

-- Programas EPG. Sin identidad estable propia en v1 (nada los referencia aún): se reemplazan
-- por fuente EPG en una transacción. start/stop en UTC; stop_utc > start_utc.
CREATE TABLE epg_programs (
    id             INTEGER PRIMARY KEY NOT NULL,
    epg_channel_id INTEGER NOT NULL REFERENCES epg_channels(id) ON DELETE CASCADE,
    start_utc      INTEGER NOT NULL,
    stop_utc       INTEGER NOT NULL,
    title          TEXT NOT NULL CHECK (length(trim(title)) > 0),
    subtitle       TEXT,
    description    TEXT,
    category       TEXT,
    episode        TEXT,
    rating         TEXT,
    extra_json     TEXT CHECK (extra_json IS NULL OR json_valid(extra_json)),
    CHECK (stop_utc > start_utc)
) STRICT;

CREATE INDEX epg_programs_window ON epg_programs (epg_channel_id, start_utc, stop_utc);
CREATE INDEX epg_programs_by_stop ON epg_programs (stop_utc);

-- Mapeo canal ↔ canal EPG: como máximo UNO por canal; varios canales pueden apuntar al mismo.
-- 'manual' nunca lo pisa el remapeo automático; los 'auto_*' se recalculan.
CREATE TABLE channel_epg_links (
    channel_id     INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    epg_channel_id INTEGER NOT NULL REFERENCES epg_channels(id) ON DELETE CASCADE,
    match_kind     TEXT NOT NULL CHECK (match_kind IN ('auto_tvg_id','auto_name','manual')),
    created_at_utc INTEGER NOT NULL,
    updated_at_utc INTEGER NOT NULL,
    CHECK (updated_at_utc >= created_at_utc)
) STRICT;

CREATE INDEX channel_epg_links_by_epg_channel ON channel_epg_links (epg_channel_id);

-- Favoritos: una fila por canal. ON DELETE CASCADE solo al purgar de verdad el canal (con su favorito).
CREATE TABLE favorites (
    channel_id     INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    created_at_utc INTEGER NOT NULL
) STRICT;

-- Historial v1 = recientes por canal (upsert). Si producto pide log de eventos, tabla nueva.
CREATE TABLE watch_history (
    channel_id          INTEGER PRIMARY KEY NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    last_watched_at_utc INTEGER NOT NULL,
    watch_count         INTEGER NOT NULL DEFAULT 1 CHECK (watch_count >= 1)
) STRICT;

CREATE INDEX watch_history_recent ON watch_history (last_watched_at_utc DESC);

-- Ajustes de app: JSON canónico por clave (validación de forma/tipo por registro de claves).
-- NUNCA secretos aquí: tokens -> secret_envelopes con purpose propio.
CREATE TABLE settings (
    key            TEXT PRIMARY KEY NOT NULL CHECK (length(key) BETWEEN 1 AND 128),
    value_json     TEXT NOT NULL CHECK (json_valid(value_json) AND length(value_json) <= 65536),
    updated_at_utc INTEGER NOT NULL
) STRICT;
```

### 3.1 Mapa de tablas

| Tabla | Papel |
|---|---|
| `schema_migrations` | Bootstrap del runner: versión, nombre, checksum SHA-256, fecha y versión de app |
| `meta` | Metadatos no secretos (`identity.version`, `identity.fingerprint_key_id`, nivel de Keystore...) |
| `crypto_keys`, `secret_purposes`, `secret_envelopes` | Claves envueltas y catálogo de propósitos; sobres AES-256-GCM por campo |
| `sources`, `epg_sources` | Fuentes M3U/Xtream y EPG; solo guardan `*_secret_id`, host saneado y estado de refresco |
| `source_epg_sources` | Asignación n:m fuente ↔ EPG, con prioridad |
| `groups` | Grupos por fuente (identidad `(source_id, name_key)`) |
| `channels` | Canales: `id` estable, señales de identidad actuales, URL de stream y logo por sobre, `ordinal`, tombstone |
| `channel_aliases` | Valores antiguos de `tvg_id`, `name_group` y `url_fp` para cambios encadenados y reversiones |
| `refresh_runs` | Historial de refrescos y contadores; `outcome IS NULL` = en curso |
| `epg_channels`, `epg_programs` | Canales XMLTV y programas en UTC; los programas se reemplazan por fuente EPG |
| `channel_epg_links` | Mapeo canal → canal EPG (uno por canal; `manual` no se pisa) |
| `favorites`, `watch_history` | Favoritos y recientes por `channel_id` (FK a `channels.id`) |
| `settings` | Ajustes en JSON; nunca secretos |

### 3.2 Decisiones de PK, FK, borrado e índices

- **PK sustitutas** `INTEGER PRIMARY KEY` en todas las entidades; **nunca** la identidad textual (ver §4). `favorites`, `watch_history` y `channel_epg_links` usan `channel_id` como PK (relación 1:0..1). Sin `WITHOUT ROWID` en v1. `sources.id` y `channels.id` se asignan con un contador monótono en `meta` (`next_source_id`, `next_channel_id`) antes del alta: así no se reciclan tras borrar o purgar y la AAD puede incluir el id. El resto puede usar el rowid normal.
- **FK activas** (`PRAGMA foreign_keys=ON` en cada conexión), con `ON DELETE` explícito. `CASCADE` de `sources` a `groups`/`channels`/`source_epg_sources`/`refresh_runs`, de `channels` a alias/favoritos/historial/links, y de `epg_sources` a canales/programas/links. `RESTRICT` en toda FK a `secret_envelopes` y de `secret_envelopes` a `crypto_keys`/`secret_purposes`: nunca se borra un sobre o una clave en uso. `SET NULL` en `channels.group_id` (solo red de seguridad en cascadas; no se borran grupos sueltos, ver §4.2) y `channels.last_seen_refresh_id`.
- **Consecuencia de `RESTRICT`:** borrar una fuente no borra sus sobres por cascada. El repositorio recoge (misma transacción) los `secret_id` de la fuente, sus credenciales y los de sus canales, borra la fuente y después esos sobres; además hay un GC de huérfanos (`NOT EXISTS` sobre todas las columnas `*_secret_id`) en mantenimiento. No se usan triggers ocultos.
- **Índices:** los de listado y guía son parciales sobre `removed_at_utc IS NULL` (`channels_active_order`, `channels_active_by_group`, `channels_active_by_name`); `epg_programs_window (epg_channel_id, start_utc, stop_utc)` sirve a la ventana de guía y `epg_programs_by_stop` a la purga. `channels_stream_key_uq` es único parcial **solo entre canales activos** (`removed_at_utc IS NULL`): un tombstone conserva su `stream_key` para poder revivir por nivel 1 y no choca con un `stream_id` reutilizado por otro canal; si un snapshot Xtream repite `stream_id` entre activos, la primera aparición lo conserva y las demás van con `stream_key = NULL`. `channels_by_tvg_id` y `channels_by_url_fp` son **no únicos** a propósito: las colisiones son legítimas. `secret_envelopes_nonce_uq (key_id, nonce)` es una red de seguridad.
- **`epg_programs` no tiene identidad estable propia en v1:** nada los referencia; se reemplazan por fuente EPG en una transacción. Si Fase 2/3 añade recordatorios o grabaciones que referencien programas, hará falta clave estable y migración.
- **`refresh_runs`** separa `source_id`/`epg_source_id` (exactamente uno). Un run con `outcome IS NULL` al arrancar se marca `interrupted`.
- **Lo que no se hace:** fusionar canales entre fuentes (duplicados entre fuentes = filas distintas), usar `ordinal` o la posición como identidad general, guardar URL completa/host con ruta o query, guardar hora local o `CURRENT_TIMESTAMP`, o usar `AUTOINCREMENT` (los ids de `sources`/`channels` salen del contador en `meta`; ver arriba).
- **`CHECK` de enums:** `kind`, `purpose` de `secret_envelopes`, `outcome`, `match_kind`... son cerrados. Ampliarlos exige reconstruir la tabla (patrón de 12 pasos, §5.4). El catálogo `secret_purposes` permite añadir propósitos con un `INSERT` de migración sin tocar el `CHECK` de la tabla.

### 3.3 Relación con el cifrado

Las tablas de dominio no tienen columnas dedicadas `url`, `username`, `password`, `token` ni cabeceras: solo `*_secret_id` hacia `secret_envelopes` (los textos libres de EPG y `extra_json` no son almacén de URLs; ver §2.2). El detalle de qué se cifra y qué queda en claro está en §2.2. `crypto_keys.usage` separa la clave de cifrado de campos (`envelope`) de la clave HMAC de huella (`fingerprint`); `crypto_keys.state` y el índice parcial garantizan una sola clave activa por uso. El formato de `wrapped_material` es opaco para SQLite y lo define el host (Keystore).

## 4. Identidad estable de canales entre refrescos

**Invariante rector:** `channels.id` es la identidad; favoritos, historial y (en el futuro) ajustes por canal referencian ese `id`. Un refresco no reutiliza ni renombra ids, no fusiona dos filas existentes y **no mueve un favorito a otro canal**: ante duda crea una fila nueva y deja la antigua como tombstone. La identidad se calcula **por fuente**; el mismo canal en dos fuentes son dos filas.

### 4.1 Señales y normalización (`identity.version = 1`)

Cada entrada del snapshot, ya validada por el adaptador, produce un candidato con: `name`, `name_key`, `group`, `group_key`, `tvg_id?`, `stream_key?`, `url`, `url_fingerprint`, `ordinal`, `logo_url?`.

| Señal | Normalización | Notas |
|---|---|---|
| `stream_key` | Texto trim; en Xtream, `stream_id` decimal | Señal más fuerte; `NULL` en M3U v1. Si el proveedor repite `stream_id` entre activos en un snapshot, la primera aparición lo conserva y las demás van a `NULL` (regla de normalización + aviso). El índice único es solo entre activos; un tombstone conserva su `stream_key` |
| `tvg_id` | Trim exacto; vacío → `NULL` | Sin casefold en v1: los ids XMLTV se tratan como exactos. Cambiar la normalización exige subir `identity.version` |
| `name_key` | NFKC → minúsculas Unicode → colapsar espacios/controles a un espacio → trim | Dependencia candidata `unicode-normalization` (parámetro de Fase 1, Q8); si no, v1 = minúsculas + colapso de espacios, documentado como limitación |
| `group_key` | Igual que `name_key`; sin grupo → `""` | El colapso evita que un nombre produzca el separador `0x1F` de la clave compuesta |
| `url_fingerprint` | HMAC-SHA-256 con la clave `fingerprint` sobre los bytes UTF-8 de la URL **exacta** (trim del parser) | 32 B. No se canonicaliza la URL en v1: cambiar esquema/host/path/query = URL nueva. La URL nunca se guarda en claro para calcularla |
| `ordinal` | Índice 0-based en el snapshot | Se actualiza en cada refresco; **solo** desempata duplicados indistinguibles (nivel 9), nunca es identidad general |

`identity.version` vive en `meta`; cambiar normalización, precedencia, huella o el uso de `ordinal` exige subirla y escribir una migración de datos que conserve `channels.id` y alias (y recalcule lo necesario desde las URLs descifradas).

### 4.2 Algoritmo de emparejamiento (determinista, por capas)

Entrada: snapshot de una fuente + canales y alias de esa fuente. Salida: para cada entrada, un `id` existente o uno nuevo; y qué canales activos quedan sin pareja.

- **Fase A:** canales activos (`removed_at_utc IS NULL`).
- **Fase B (solo si quedan entradas sin pareja):** tombstones, y solo con señales fuertes: niveles 1, 2, 4 y 7 y alias `tvg_id`/`url_fp`. **No** se revive un tombstone por nombre+grupo ni por ocurrencia (un nombre reutilizado no debe recuperar un favorito ajeno).
- **Regla de unicidad mutua:** en cada nivel se construye una clave por entrada y por canal. Solo se emparejan si hay **exactamente una** entrada y **exactamente un** canal con esa clave. Si hay 2×1, 1×2 o 2×2, ese nivel no se usa: se pasa al siguiente. Lo ya emparejado sale de las pools. El resultado no depende del orden salvo en el nivel 9 (duplicados indistinguibles).
- **Desempate por orden:** solo en el nivel 9 y solo dentro de una clase de tupla idéntica; emparejar en orden de `ordinal` es seguro porque los elementos son indistinguibles entre sí.

| Nivel | Clave / evidencia | Qué absorbe |
|---|---|---|
| 1 | `stream_key` (no nulo) | Todo salvo cambio de `stream_id` en Xtream |
| 2 | `tvg_id` (no nulo) | Cambio de nombre, grupo y URL |
| 3 | `(tvg_id, name_key)` | Cambio de URL/grupo; desempata `tvg-id` duplicado por nombre |
| 4 | `(tvg_id, url_fp)` | Cambio de nombre/grupo con `tvg-id` duplicado |
| 5 | `(name_key, group_key)` | Cambio de `tvg-id` y de URL; en ambos lados la clave debe ser única |
| 6 | `(name_key, url_fp)` | Cambio de `tvg-id` y de grupo |
| 7 | `url_fp` | Cambio de `tvg-id`, nombre y grupo (si la URL es única en ambos lados) |
| 8 | Alias: `tvg_id` actual ∈ alias `tvg_id`; luego `(name_key, group_key)` ∈ alias `name_group`; luego `url_fp` ∈ alias `url_fp` | Cambios encadenados y reversiones |
| 9 | Tupla completa idéntica `(stream_key?, tvg_id?, name_key, group_key, url_fp)` | Duplicados **indistinguibles**: se emparejan `min(entradas, canales)` por `ordinal` (sobrantes de entrada = altas; sobrantes de canal = tombstone), como en el ejemplo 2→3/3→2 de §4.3 |

**Después de emparejar, en la misma transacción `BEGIN IMMEDIATE`:**

- **Pareja:** actualizar en la fila existente `name`, `name_key`, `group_id`/`group_key`, `tvg_id`, `stream_key`, `url_fingerprint`, `ordinal`, `last_seen_at_utc`, `last_seen_refresh_id`; limpiar `removed_at_utc` si estaba tombstone. Antes de sobrescribir, insertar en `channel_aliases` los valores viejos que cambian (`tvg_id`, `name_group`, `url_fp`). El `id` no cambia. Si la URL o el logo cambian, actualizar o crear su sobre.
- **Entrada sin pareja:** `INSERT` de canal nuevo con sus sobres y su `stream_key` si procede.
- **Canal activo sin pareja:** `removed_at_utc = ahora` (tombstone). No se borra: conserva id, sobres, alias, favoritos e historial.
- **Grupos:** upsert por `(source_id, name_key)`; `sort_order` = orden de primera aparición; se actualiza el nombre visible. Los grupos no se podan al quedarse sin canales: viven mientras viva la fuente (la UI puede ocultar los que no tengan canales activos). Así `group_id` y `group_key` no se desincronizan; si un canal cambia de grupo, ambos se actualizan en la misma transacción.
- **Atomicidad:** todo el refresco (reconciliación, sobres, grupos, contadores, `outcome='ok'`, `last_*`) es una transacción. Si falla, rollback y la BD queda con el snapshot anterior. Ante fallo de red o de parseo **no se toca ningún canal**. `refresh_runs` se inserta al inicio fuera de esa transacción para dejar rastro; un run con `outcome IS NULL` al arrancar se marca `interrupted`.
- **Salvaguarda de snapshot (aceptado, Q6, DAT-06):** un snapshot anómalamente pequeño respecto al refresco anterior (<50 % de canales activos) se aborta con `suspicious_snapshot` salvo confirmación explícita. Un error del proveedor no debe tumbar la biblioteca.
- **Rendimiento del matching:** cargar los canales de la fuente en memoria (3.000 filas) y emparejar con mapas en Rust; los índices de BD son para las consultas de la app. Para fuentes enormes se puede paginar por `source_id`; el algoritmo es el mismo.

**Emparejamiento EPG (independiente):** tras refrescar canales/EPG, para cada canal sin link `manual` se buscan candidatos en las fuentes EPG asignadas por `source_epg_sources.priority`; el auto por `tvg_id` exacto elige el de menor prioridad, luego menor `epg_source_id`, luego menor `id`. Un `auto_name` por `display_name_key` único queda como parámetro de Fase 1 a validar (Q8). Los links `auto_*` se recalculan cuando cambia `tvg_id` o la asignación; `manual` nunca se pisa. Los `epg_channels` se hacen upsert por `(epg_source_id, epg_id)` y no se borran si desaparecen.

### 4.3 Colisiones: reglas y contraejemplos

1. **Varios canales con el mismo `tvg-id`:** el nivel 2 no es único y se descarta; se intentan `tvg_id+name_key`, `tvg_id+url_fp` y los niveles 5–7. Si ninguno desempata y las tuplas difieren, no se fusionan: entradas sin pareja = filas nuevas, antiguos = tombstone. Si las tuplas son idénticas, se aplica el nivel 9 por ocurrencia.
2. **Mismo nombre+grupo en dos canales:** el nivel 5 no es único; desempatan `tvg-id` o URL. Si no, no se empareja.
3. **Misma URL en varios canales o grupos** (habitual en M3U: mismo stream en «News» y «Backup»): `url_fp` no es único; se usan nombre+grupo u otras señales. Nunca se usa la URL sola si es ambigua.
4. **Duplicados exactos** (mismo `tvg-id`, nombre, grupo y URL): indistinguibles para el usuario; se emparejan por ocurrencia. Si pasan de 2 a 3, las dos primeras conservan id y la tercera es nueva; si vuelven a 2, la sobrante queda tombstone.
5. **`tvg-id` vacío** se normaliza a `NULL` y no cuenta como clave.
6. **`tvg-id` distinto con el mismo nombre+grupo:** el nivel 5 los empareja (se asume corrección/renombrado del id). Si fueran canales distintos con el mismo nombre en el mismo grupo, es indistinguible: riesgo documentado de la heurística.

**Contraejemplo que no debe fusionar:** dos canales antiguos con la misma URL y distinto nombre; llega un único superviviente con nombre nuevo y esa URL común. El nivel 7 no es único en el lado antiguo (2 candidatos) y no se empareja; fila nueva. Otro: dos entradas nuevas que solo comparten nombre con un único canal antiguo → 2×1, no se empareja.

### 4.4 Renombrados y cambios: ejemplos sintéticos

Base: fuente M3U `demo` (sin `stream_key`), canal `id=101`, `tvg_id="news.one"`, nombre «Canal Demo», grupo «Noticias», URL `https://stream.demo.invalid/live/demo/news-one.m3u8`.

| Caso | Snapshot nuevo (delta) | Nivel | Resultado |
|---|---|---|---|
| Solo cambia el nombre | `name="Canal Demo HD"` | 2 (`tvg_id`) | Mismo id; alias `name_group`; favorito intacto |
| Solo cambia `tvg-id` | `tvg_id="news.one.hd"` | 5 (`name+group`) o 7 (URL) | Mismo id; alias `tvg_id` |
| Solo cambia la URL (token rotado) | `…?token=demo-2` | 2 | Mismo id; sobre actualizado; alias `url_fp` |
| Solo cambia el grupo | `group="Informativos"` | 2 | Mismo id; grupo nuevo; alias `name_group` |
| Cambian `tvg-id` y nombre; URL igual | `tvg_id="n2"`, `name="Demo 2"` | 7 (`url_fp` 1:1) | Mismo id; alias de ambos |
| Cambian nombre y URL; `tvg-id` igual | `name="Demo 2"`, URL nueva | 2 | Mismo id |
| Cambian `tvg-id`, nombre y grupo; URL igual | todo menos URL | 7 (si es único) | Mismo id |
| Cambian `tvg-id`, nombre, grupo y URL a la vez | todo distinto | ninguno | **Fila nueva**; el antiguo, tombstone; el favorito/historial no se transfieren a ciegas |
| Cambio encadenado | R1→R2 cambia `tvg-id` (empareja por URL); R2→R3 vuelve el `tvg-id` viejo y cambia la URL | 8 (alias `tvg_id`) | Mismo id |
| Canal desaparece | sin entrada | — | `removed_at_utc=ahora`; favorito/historial intactos |
| Reaparece con mismas señales | mismo `tvg_id`/URL o `stream_key` | Fase B, 1/2/4/7 | **Mismo id**; se limpia el tombstone |
| Reaparece solo con mismo nombre+grupo | sin `tvg_id` y URL distinta | ninguno | Fila nueva; no se resucita un favorito por nombre |
| Xtream: cambia el nombre; `stream_id=42` igual | `name="Demo 2"` | 1 | Mismo id |
| Xtream: cambia `stream_id`; nombre+grupo iguales | `stream_id=77` | 5 | Mismo id; `stream_key` actualizado |
| Duplicados exactos ×2 → ×3 | 3 entradas iguales | 9 para las 2 primeras; nueva para la 3.ª | ids 1 y 2 conservados; id 3 nuevo |

### 4.5 Desaparición, reaparición, retención y datos de usuario

- Un refresco correcto marca como tombstone todo canal activo sin pareja. No se borran filas ni sobres; favoritos, historial y alias sobreviven.
- Un tombstone puede revivir en Fase B con señales fuertes; conserva su id.
- **Purga (aceptada, Q4, DAT-04):** solo un tombstone sin favorito ni historial y con ≥90 días desde `last_seen_at_utc` (criterio implementado en el spike: `last_seen_at_utc <= now − 90 días`, no `removed_at_utc`); barrido en mantenimiento. Un favorito o historial mantiene vivo el canal indefinidamente (la UI debe poder mostrarlo como «no disponible»). Favoritos e historial solo se borran al eliminar la fuente, con confirmación.
- **Favoritos/historial/ajustes nunca se reasignan automáticamente a otro id.** Si un canal desaparece, su favorito apunta al id original.
- **Fuente recreada:** borrar y volver a añadir la misma lista crea un `source_id` nuevo y no transfiere favoritos; editar la URL de una fuente existente conserva `source_id` e identidad. La UI debe ofrecer «editar fuente» antes que «borrar y añadir».
- **Xtream y M3U** producen el mismo `ChannelCandidate`; la lógica de identidad es agnóstica al adaptador. Los fixtures de AG-009 deben cubrir ambos formatos.

### 4.6 Invariantes comprobables

1. `channels.id` es inmutable para la fila; un refresco no cambia ids de canales emparejados; no se reutiliza un id mientras la fila exista y los contadores de `sources`/`channels` en `meta` impiden reciclarlos tras borrar o purgar.
2. Un canal pertenece a una sola fuente; `(source_id, stream_key)` es único **entre canales activos** cuando `stream_key IS NOT NULL`; un tombstone puede conservar su `stream_key`.
3. Todo canal activo tiene `removed_at_utc IS NULL` y un sobre `channel.stream_url` válido.
4. Los canales activos de una fuente tienen `ordinal` 0..n-1 sin duplicados tras un refresco correcto (invariante de test; no hay UNIQUE por la fase de transición).
5. Máximo un favorito e historial por canal; `watch_count ≥ 1`; favorito ⇒ el canal existe (FK).
6. Máximo un link EPG por canal; varios canales pueden apuntar al mismo `epg_channel`; `match_kind='manual'` no se modifica en remapeos automáticos.
7. `epg_programs.stop_utc > start_utc`; `(epg_source_id, epg_id)` único; no hay programas con `epg_channel_id` de otro EPG.
8. Todo secreto existe solo como sobre cifrado; `key_id` existente; `purpose` en catálogo; nonce único por clave; `ciphertext` ≥ tag.
9. Ninguna columna dedicada de dominio contiene URL, usuario, contraseña o token; los textos libres de EPG no se usan como almacén de URLs y `extra_json` pasa una allowlist; el test escanea BD, WAL y backup con marcadores sintéticos.
10. El emparejamiento de un refresco es inyectivo: cada entrada nueva tiene ≤1 id existente; cada canal existente empareja con ≤1 entrada.
11. Idempotencia: refrescar dos veces con el mismo snapshot (mismo reloj) da los mismos ids, 0 altas, 0 bajas y 0 cambios de favoritos.
12. `schema_migrations` y `PRAGMA user_version` coinciden; los checksums aplicados coinciden con los compilados.
13. `channels.group_id IS NULL` ⇔ `group_key = ''`, y un `group_id` no nulo pertenece a un grupo de la misma fuente (invariante de test/repositorio; SQLite no la expresa con una FK simple y `SET NULL`).

## 5. Plan de migraciones

### 5.1 Versionado

- **Fuente de verdad:** `schema_migrations` (versión, nombre, `checksum` SHA-256 del texto de la migración, `applied_at_utc`, `app_version`). **Espejo rápido:** `PRAGMA user_version = MAX(version)`, escrito en la misma transacción que la migración. Al abrir, si ambos no coinciden → error de estado; no se migra a ciegas.
- **Identificación del fichero:** `PRAGMA application_id = 0x54565253` («TVRS»). Si al abrir es distinto de 0 y del nuestro → `NotATiviRustDatabase`; si es 0 y hay tablas → error, no se adopta una BD ajena. Fichero nuevo/vacío con `user_version=0` = instalación nueva.
- **Migraciones ordenadas e inmutables:** `0001_init.sql`, `0002_…sql`; una vez publicada una versión no se edita (el test de checksum falla en arranque y el PR se rechaza). Los cambios de esquema son migraciones nuevas; para cambiar un `CHECK` o una columna se reconstruye la tabla (§5.4). Cada migración tiene nombre, checksum y `app_version` que la introduce.
- **Instalación nueva = mismas migraciones desde 0**, no un esquema v1 aparte. La ruta nueva y la de upgrade ejecutan el mismo SQL y los tests comparan el esquema resultante con una instantánea de referencia.
- **`identity.version`** (`meta`) versiona las reglas de §4; un cambio de normalización, precedencia o huella exige migración de datos aparte.

### 5.2 Runner de migración (orden exacto propuesto)

Se ejecuta **fuera del hilo de UI** (worker de arranque; la UI muestra carga y no consulta la BD hasta que termina), con mutex de proceso y timeout (p. ej. 30 s duros con barra de progreso; cifra a validar). Pasos:

1. Abrir conexión; `foreign_keys=ON`, `busy_timeout=5000`, `journal_mode=WAL`, `trusted_schema=OFF`, `synchronous=FULL` durante la migración. Comprobar `application_id`; leer `user_version` y `schema_migrations`.
2. **Downgrade:** si `user_version > LATEST` (o hay filas de migración con versión > LATEST) → `SchemaTooNew { found, supported }`; **no escribir nada**; la UI pide actualizar la app. No se ofrece «abrir igualmente».
3. Verificar que las migraciones compiladas con `version <= user_version` coinciden en nombre y checksum con `schema_migrations`; si no → `MigrationChecksumMismatch`, no continuar.
4. `PRAGMA quick_check` inicial (el coste se mide; si es caro en BD grandes, hacerlo tras migrar y en mantenimiento, no en cada arranque).
5. Para cada migración pendiente, en orden:
   - Comprobar espacio (estimación: `page_count * page_size * 2` + margen) y que existe el directorio privado de backups.
   - `PRAGMA wal_checkpoint(TRUNCATE)` para reducir el WAL antes de copiar.
   - **Backup:** `VACUUM INTO '<ruta>'` (ruta generada por la app dentro de almacenamiento privado; `VACUUM INTO` falla si el fichero existe). Verificar el backup abriéndolo en solo lectura: `quick_check` y `user_version` de origen. Se conserva el backup verificado de la última migración correcta hasta que exista otro verificado; los anteriores se borran **solo tras** el éxito. Es el que se usa para restaurar (§5.3).
   - `BEGIN IMMEDIATE`; re-leer `user_version`; aplicar **solo** la migración `N+1`. El SQL de la migración no lleva `BEGIN`/`COMMIT`/`PRAGMA foreign_keys`; el runner los gestiona. Si hay rebuild con FKs: `foreign_keys=OFF` antes de `BEGIN`, `foreign_key_check` antes de `COMMIT` y restaurar `foreign_keys=ON`.
   - Registrar la fila de `schema_migrations` y fijar `PRAGMA user_version = N+1`; `COMMIT`.
   - Tras el commit: `quick_check`; si no es `ok`, restaurar el backup y devolver error. Restaurar `synchronous` a la política normal.
6. Si algo falla: `ROLLBACK` (la BD queda en la versión anterior), no se registra la versión, se conserva el backup y se registra un diagnóstico saneado (código, versiones; sin SQL con datos). Se reintenta en el siguiente arranque. Si el proceso muere a mitad, WAL/rollback deja la versión anterior; un backup huérfano se limpia al arrancar.
7. Si `user_version == LATEST`, el camino caliente no hace backup ni `quick_check` completo salvo política de mantenimiento.

**Por qué backup antes y no solo después:** una migración con un bug puede corromper lógicamente sin que `quick_check` falle; se quiere una copia de la versión previa para recuperación. El backup contiene los mismos sobres cifrados y datos claros: es igual de sensible, va en almacenamiento privado, en `no_backup`, se incluye en el borrado de datos y nunca en nube ni repositorio. `VACUUM INTO` funciona con WAL y hace una foto consistente; una copia de ficheros exigiría checkpoint y copiar también `-wal`, o usar la backup API.

### 5.3 Recuperación y protección contra downgrade

- **Fallo durante la migración** → rollback automático; BD en versión anterior; la app no sigue usando un esquema que no entiende hasta que el reintento funcione. El backup se conserva.
- **Corrupción detectada** (`quick_check` falla tras migrar o al abrir): ofrecer restauración desde el backup verificado más reciente; cerrar conexiones, eliminar `-wal`/`-shm` del destino, copiar el backup a un temporal y renombrar atómicamente; reabrir y `quick_check`. Restaurar pierde los datos posteriores: solo con confirmación o en un flujo de recuperación explícito. **Estado en el spike (ola 2):** si `quick_check` falla tras migrar, el runner conserva el backup verificado y devuelve error; la restauración automática **no** está implementada (paso manual pendiente de Fase 1). Tampoco hay timeout cooperativo ni concurrencia multiproceso. Ver §9.4.
- **Downgrade de app** (instalar versión antigua sobre BD nueva): `SchemaTooNew`, sin tocar el fichero; no hay «down-migrations».
- **Checksum cambiado** → `MigrationChecksumMismatch`; no continuar.
- **Clave ausente** no es un fallo de migración de esquema: una migración de datos que necesite descifrar (p. ej. recálculo de huella) aborta limpiamente; las migraciones DDL no necesitan clave.
- **Timeout:** el runner corre en worker con `sqlite3_progress_handler` (o equivalente) y deadline; al vencer, interrumpe y hace rollback; devuelve `MigrationTimeout`. No se abre la BD a la UI hasta terminar el rollback.
- **Concurrencia:** un solo escritor; mutex de proceso; `BEGIN IMMEDIATE`. Un solo proceso (proceso principal) migra; no hay `ContentProvider` multiproceso en el diseño.

### 5.4 Actualización masiva de datos y rebuild

- DDL en SQL puro dentro de la migración. Backfills complejos en Rust por lotes con keyset pagination (`WHERE id > ? ORDER BY id LIMIT 1000`), dentro de la misma transacción para atomicidad; no cargar 50 000 programas en memoria si se puede evitar.
- **Rebuild de tabla** (cambiar `CHECK`/columna): patrón de 12 pasos de SQLite — `foreign_keys=OFF`, `BEGIN IMMEDIATE`, crear tabla nueva, copiar datos, borrar la vieja, renombrar, recrear índices, `foreign_key_check`, `COMMIT`, `foreign_keys=ON`. Probar con FKs activas y datos sintéticos.
- `VACUUM INTO` no puede ir dentro de una transacción (se ejecuta antes del `BEGIN`). No hacer `VACUUM` normal en arranque; si hiciera falta, en mantenimiento con espacio y tiempo acotados.
- Coste esperado de una migración con 3.000/50.000: backup (`VACUUM INTO`) + DDL/backfill + `quick_check`; objetivo en §6.4, **no medido**.

### 5.5 Rotación de claves e identidad

- **Cifrado:** en la misma transacción se retira la clave `envelope` anterior y se crea la nueva `active` (por el índice único parcial, primero el `UPDATE` de retirada); se recifran todos los sobres de la clave antigua por lotes. Si se interrumpe, la clave vieja sigue siendo válida para los sobres que aún la usan (no se borra hasta `NOT EXISTS` en `secret_envelopes.key_id`).
- **Huella:** nueva clave `fingerprint` activa; recalcular `channels.url_fingerprint` desde las URLs actuales descifradas en una transacción y actualizar `meta('identity.fingerprint_key_id')`. Los alias `channel_aliases(kind='url_fp')` representan URLs históricas que ya no se guardan: no se pueden recalcular y se **descartan** en la rotación (se conservan los alias `tvg_id` y `name_group`). Si una URL actual no se puede descifrar, abortar sin dejar huellas de dos claves mezcladas.
- Ambas rotaciones son migraciones de datos versionadas con tests de fallo y rollback; no cambian `user_version` salvo que se empaqueten en una migración.

### 5.6 Pruebas de migración

Matriz en §6.6 (`DM-M01`…`DM-M10`). En resumen: instalación nueva; upgrade desde **cada versión publicada** con una BD congelada (hasta la primera release solo hay v1; el arnés `from_v1/` debe quedar listo); fallo inyectado en mitad; backup corrupto; downgrade/`application_id`/checksum; corrupción; timeout; concurrencia; rotación de huella; y migración con 3.000/50.000 para medir tiempo y WAL. No se confía solo en las migraciones actuales si pudieran cambiar: los fixtures de versión se congelan.

## 6. Plan de pruebas y rendimiento

> **Esta sección contiene el plan de pruebas y los presupuestos, no resultados.** No existe crate de persistencia de producto ni app Android; la sintaxis del DDL se validó en §3. El spike de escritorio de la ola 2 (2026-12-25) ejecutó parte de las operaciones de §6.2 con datos sintéticos en un host macOS: sus mediciones reales y límites están en §9. Los presupuestos de §6.4 siguen siendo objetivos de producto y requieren medición en TV real (emulador solo como referencia).

### 6.1 Generador sintético (3.000 canales / 50.000 programas)

- **Determinista:** PRNG con semilla fija (p. ej. `0x54565207`), sin `SystemTime`, sin red. Dos representaciones del mismo corpus: **M3U** y **Xtream**. Hosts `stream-XX.demo.invalid`, `epg.demo.invalid`, `cdn.demo.invalid`; sin IPs ni dominios reales; secretos sintéticos con marcadores únicos (`DEMO_TOKEN_…`) para el test de ausencia en claro.
- **Escenario principal:** 3.000 canales, ~60 grupos de tamaño desigual (nombres de 3–60 caracteres, Unicode/acentos/emoji, algunos duplicados); `tvg-id` en ~92 %, con ~120 pares que comparten `tvg-id` (colisión legítima) y ~8 % sin `tvg-id`; 3.000 canales EPG y **50.000 programas** repartidos en ellos (10–40 por canal, ~3 días de horizonte, títulos 10–60 caracteres, descripciones 0–400, categorías); URLs de stream de 60–160 B con token; logos en ~60 %; 2 fuentes (M3U y Xtream) o 1 según la prueba; 500 favoritos y 300 filas de historial para medir listas.
- **Corpus pequeño de identidad** (~60 canales, determinista): duplicados de `tvg-id`, duplicados exactos, misma URL en dos grupos, renombrados encadenados, retorno de valores viejos, reapariciones, Unicode, `#EXTGRP`, `tvg-id` vacío... Es el material de §4.3/§4.4. Puede generarlo AG-009 y compartirse como fixtures.
- **Dónde:** tests de integración de la futura crate de storage (`crates/tivirust-storage/tests/`) con BD temporal (`tempfile`), reloj inyectado y sin red. El corpus grande va en `#[ignore]`/feature opt-in; un smoke reducido (300/5.000) en CI. Rendimiento en `--release` y dispositivo, no en CI.

### 6.2 Operaciones y consultas representativas (a medir)

1. **Arranque en frío:** abrir BD, PRAGMAs, comprobar versión, primera lectura de ajustes; con y sin `quick_check`.
2. **Lista de canales** por fuente y por grupo, orden `ordinal`, 3.000 filas, flag de favorito; ventana de 50 y lista completa.
3. **Guía — ventana** `[t0, t0+4h)` para (a) 8–50 canales visibles y (b) los 3.000 canales; join canal → link → programa; `ORDER BY c.ordinal, p.start_utc`.
4. **Detalle de programa** por `epg_programs.id` (PK).
5. **Búsqueda de canal** `name_key LIKE '%term%'` con `source_id` y activos; término común y raro; decidir tras medir si hace falta FTS5.
6. **Favoritos / historial:** listar favoritos (JOIN a canales activos), top 50 recientes; toggle favorito y upsert de historial con commit.
7. **Resolver/descifrar URL de stream:** leer canal y descifrar su sobre; medir y comprobar que no se loguea.
8. **Refresco completo de fuente (3.000 canales):** parseo aparte + reconciliación + upserts + sobres + commit; altas/actualizaciones/bajas; tamaño de WAL.
9. **Refresco EPG (50.000 programas):** parseo aparte + delete/insert por fuente + commit + checkpoint; pico de WAL.
10. **Mapeo EPG** de 3.000 canales por `tvg_id` (alta y remapeo).
11. **Migración** v1→v2 sintética (añadir columna + backfill de 3.000 canales) con 3.000/50.000 ya cargados: backup + DDL + backfill + `quick_check`; tiempo y espacio.
12. **Mantenimiento/purga:** borrar programas con `stop_utc < ahora − 24h`; purgar tombstones > 90 días no referenciados.

### 6.3 Índices y `EXPLAIN QUERY PLAN`

Cada consulta de §6.2 tiene un test que ejecuta `EXPLAIN QUERY PLAN` y **falla** si aparece un `SCAN` de tabla sobre `channels`, `epg_programs` o `epg_channels` en las consultas calientes. Las formas siguientes son las esperadas antes de medir; el plan real obtenido en el spike de la ola 2 (y sus desviaciones) está en §9.3 y debe leerse junto con esta lista.

- Lista por fuente: `SEARCH channels USING INDEX channels_active_order (source_id=? AND removed_at_utc=?)`; por grupo, `channels_active_by_group`.
- Guía: `SEARCH channels` → `SEARCH channel_epg_links` (PK `channel_id`) → `SEARCH epg_programs USING INDEX epg_programs_window (epg_channel_id=? AND start_utc<?)` con `stop_utc>` como filtro. Evitar `SCAN epg_programs` y ordenaciones grandes.
- Detalle: `SEARCH epg_programs USING INTEGER PRIMARY KEY (rowid=?)`.
- Favoritos: `SCAN favorites` (pequeño) + `SEARCH channels USING INTEGER PRIMARY KEY`; historial por `watch_history_recent`.
- Búsqueda: `channels_active_by_name` si es prefijo; con `%` inicial, recorrido acotado del índice parcial y filtro. Si no entra en presupuesto, evaluar FTS5.
- Purga: `epg_programs_by_stop`; borrado por fuente usando `epg_channels` + `epg_programs_window`.
- `foreign_key_check` solo en migraciones/tests; `quick_check` en migración/mantenimiento.

### 6.4 Presupuestos propuestos (objetivos de producto; mediciones de escritorio en §9)

| Operación | Objetivo | Notas |
|---|---|---|
| Abrir BD + versión (caliente, sin `quick_check`) | p95 ≤ 20 ms | excluye migración y carga de UI |
| Lista 3.000 canales (materializada en Rust) | p95 ≤ 50 ms | 50 visibles: p95 ≤ 10 ms |
| Ventana de guía 4 h × 50 canales | p95 ≤ 30 ms | incluye join y materialización; UI virtualiza |
| Ventana de guía 4 h × 3.000 canales | p95 ≤ 250 ms | ~2.800 programas; medir pico de memoria |
| Detalle de programa | p95 ≤ 5 ms | por PK |
| Búsqueda de canal (substring, 3.000) | p95 ≤ 30 ms | si no, evaluar FTS5 |
| Favoritos / recientes (top 50) | p95 ≤ 10 ms | |
| Toggle favorito (write + commit) | p95 ≤ 15 ms | con `synchronous=NORMAL`; comparar con `FULL` |
| Resolver/descifrar URL de stream | p95 ≤ 2 ms | depende de la suite y de Keystore |
| Refresco de 3.000 canales (parte BD) | p95 ≤ 1,0 s | sin parseo ni red; commit incluido |
| Refresco EPG 50.000 programas (parte BD) | p95 ≤ 2,5 s | delete+insert+commit; sin parseo |
| Arranque en frío (abrir + primera ventana) | p95 ≤ 400 ms | sin migración; medir en TV, no en host |
| Migración v1→v2 con 3.000/50.000 | p95 ≤ 3 s | backup + DDL + backfill + `quick_check`; fuera del hilo de UI |
| Tamaño de BD tras el dataset principal | ≤ 40 MiB | `page_count*page_size` y tamaño real |
| WAL tras checkpoint | ≤ 1 MiB | `wal_checkpoint(TRUNCATE)`; medir pico en refresco |
| Pico de memoria (delta RSS) en refresco EPG | ≤ 64 MiB | host `ru_maxrss`; Android `dumpsys meminfo` |
| Pérdida de favoritos tras refresco/renombrado | 0 | invariante, no presupuesto temporal |

**Mediciones de escritorio (ola 2):** la tabla de resultados reales del spike —host Apple M4 Pro, no TV— está en §9.2. Varias filas de esta tabla se cumplen con margen en escritorio; las cotas de producto siguen pendientes de TV real.

**Cómo medir:** harness Rust de integración que crea BD temporal, carga el dataset y ejecuta cada operación con warm-up (≥20 iteraciones; ≥100 para consultas), registrando p50/p95/p99/max; distinguir caliente y frío; guardar `EXPLAIN QUERY PLAN` como evidencia; medir tamaños con `PRAGMA page_count/page_size/freelist_count` y `ls -l` de `.db`, `.db-wal`, `.db-shm`; memoria con `getrusage`/`/proc` en host y `dumpsys meminfo`/`Debug.MemoryInfo` en Android; separar parseo, red (no en tests) y BD. No mezclar debug/CI con release. Las cotas de producto se validan en TV real.

### 6.5 Tipos de prueba

- **Unitarias (sin BD):** normalización Unicode/espacios, codificación de `name_group` sin ambigüedad, HMAC determinista y dependiente de clave, tabla de niveles y colisiones (§4.3/§4.4), retención, validación de JSON de ajustes, AAD/sobre con puerto de clave falso.
- **Integración (BD temporal):** esquema y PRAGMAs; CHECK/FK; ciclo de vida de sobres (alta/actualización/borrado/GC/`RESTRICT`); refresco atómico, idempotencia, renombrados, colisiones, reaparición, alias; favoritos/historial; borrado de fuente; EPG; migraciones (runner, backup, rollback, downgrade, checksum, corrupción, restore); claves ausentes; escaneo de secretos en BD/WAL/backup; `EXPLAIN QUERY PLAN`.
- **Propiedades (proptest o generador propio):** refrescar dos veces = punto fijo; permutar entradas distintas no cambia el emparejamiento salvo duplicados exactos; inyectividad; todo activo sin pareja queda tombstone y todo tombstone emparejado revive; favoritos intactos; `stream_key` único entre activos; toda pareja comparte la señal del nivel que la emparejó o es ocurrencia de tupla idéntica; ninguna clave duplicada empareja en nivel no único.
- **Dispositivo real (pendiente):** Keystore (nivel real, invalidación, reinstalación/actualización), tiempos de SQLite/WAL/checkpoint y memoria en TV, arranque en frío, ANR/timeout de migración, `VACUUM INTO` en almacenamiento Android, backup/restauración, corte de energía/`synchronous`, guía 3.000/50.000 con D-pad (el render es de UI; la consulta se mide aquí). Emulador = referencia, no sustituto de TV.

### 6.6 Matriz de pruebas (IDs para trazabilidad)

| ID | Capa | Datos / escenario | Resultado esperado |
|---|---|---|---|
| DM-U01 | Unitaria | Nombres Unicode/espacios/mayúsculas | `name_key` determinista y estable |
| DM-U02 | Unitaria | `tvg-id` vacío, `tvg-chno`, atributos raros | `tvg_id` NULL si vacío; `tvg-chno` no es identidad |
| DM-U03 | Unitaria | URL con token; misma URL, tokens distintos | HMAC 32 B; distinta con URL distinta; igual con misma URL y clave |
| DM-U04 | Unitaria | Tabla de renombrados §4.4 | Empareja por el nivel esperado o crea fila nueva si todo cambia |
| DM-U05 | Unitaria | Colisiones §4.3 | Nunca empareja si el nivel no es 1:1; duplicados exactos por ocurrencia |
| DM-U06 | Unitaria | Retención de tombstones | No purga favorito/historial; purga lo no referenciado pasado el umbral |
| DM-U07 | Unitaria | JSON de ajustes inválido / clave larga | Rechazo tipado; no se escribe |
| DM-U08 | Unitaria | Sobre/AAD con puerto de clave falso | Round-trip; manipular nonce/ciphertext/AAD/`key_id` → fallo de autenticación |
| DM-I01 | Integración | DDL v1 + `integrity_check`/`foreign_key_check` | `ok`, tablas STRICT, columnas esperadas |
| DM-I02 | Integración | Alta de fuentes M3U/Xtream con CHECK de credenciales | Válidos pasan; Xtream sin usuario/pass falla; M3U con credenciales falla |
| DM-I03 | Integración | Borrar fuente con canales/favoritos/alias | Cascadas correctas; 0 sobres huérfanos; `foreign_key_check` vacío |
| DM-I04 | Integración | Refresco: mismo snapshot 2× | Mismos ids, 0 altas/bajas/cambios; favoritos intactos |
| DM-I05 | Integración | Refresco con renombrado (`tvg-id`, nombre, URL) | Mismo id; alias guardados; favorito/historial apuntan al mismo id |
| DM-I06 | Integración | Refresco con «todo cambia» | Fila nueva; antiguo tombstone; favorito no se transfiere |
| DM-I07 | Integración | Canal desaparece y reaparece con mismas señales | Tombstone y mismo id al volver; favorito conservado |
| DM-I08 | Integración | Reaparición solo por nombre+grupo | No revive tombstone; fila nueva si no hay señal fuerte |
| DM-I09 | Integración | Fallo simulado a mitad del refresco | Rollback: snapshot anterior intacto, `refresh_runs` failed/interrupted |
| DM-I10 | Integración | Snapshot sospechosamente pequeño | Aborta con `suspicious_snapshot`; no marca bajas masivas |
| DM-I11 | Integración | EPG: upsert canales, reemplazo programas, link manual | `auto_*` recalculados; `manual` preservado; programas atómicos; `stop_utc > start_utc` |
| DM-I12 | Integración | Borrar/actualizar canal con logo y stream; restaurar | Sobres antiguos eliminados/GC; solo los referenciados viven |
| DM-I13 | Integración | Escanear BD, `-wal` y backup sintéticos | Ningún token/URL/usuario/contraseña sintéticos en claro; solo cifrados |
| DM-I14 | Integración | `EXPLAIN QUERY PLAN` de §6.2 | Sin `SCAN` de tablas grandes en consultas calientes; índice esperado |
| DM-I15 | Integración | Toggle favorito/historial | Upsert idempotente; commit; lecturas ordenadas; contadores correctos |
| DM-I16 | Integración | Clave ausente / `key_id` desconocido / descifrado falla | Error tipado, sin pánico, sin fallback a claro, sin URL en el mensaje/log |
| DM-I17 | Integración | Xtream: tombstone con `stream_key=42`; un activo recibe 42 emparejado por `tvg_id` | Sin choque con `channels_stream_key_uq` (solo activos); refresco OK; reaparición correcta |
| DM-I18 | Integración | Grupo sin canales, cambio de grupo, borrado de fuente | `group_id`/`group_key` coherentes; los grupos no se podan sueltos; `group_id` de la misma fuente |
| DM-I19 | Integración | Xtream: URL de stream derivada | Se persiste cifrada, no aparece en claro; `url_fingerprint` HMAC se calcula; la reproducción la descifra |
| DM-I20 | Integración | Borrar fuente/canal de mayor id y crear otro | El contador de `meta` asigna ids nuevos; no se reutilizan |
| DM-I21 | Integración | `extra_json`/texto EPG con URL sintética | `extra_json` rechaza claves con URL; el texto libre no se usa como almacén; el escaneo no confunde marcadores |
| DM-M01 | Migración | Nueva BD desde 0 | Aplica 0001; `user_version=1`; `schema_migrations` con checksum |
| DM-M02 | Migración | BD v1 congelada con datos → LATEST | Migra; datos/ids/favoritos/alias intactos; `quick_check` ok; backup existe |
| DM-M03 | Migración | Fallo a mitad de una migración | `user_version` y datos en versión anterior; backup conservado; reintento funciona |
| DM-M04 | Migración | `user_version` futuro / `application_id` ajeno / checksum cambiado | Error tipado; fichero no se modifica |
| DM-M05 | Migración | Backup corrupto o no verificable | No se migra; error claro |
| DM-M06 | Migración | Corrupción de BD tras migrar | `quick_check` falla → flujo de restauración desde backup verificado |
| DM-M07 | Migración | BD con 3.000/50.000 → v2 | Tiempo/espacio dentro del objetivo (a validar); `foreign_key_check` vacío |
| DM-M08 | Migración | Timeout / interrupción cooperativa | Rollback; estado consistente; `MigrationTimeout` |
| DM-M09 | Migración | No-UI-thread / single-writer | Arranque no bloquea UI; dos runners concurrentes no migran dos veces |
| DM-M10 | Migración/datos | Rotación de la clave `fingerprint` con alias `url_fp` históricos | `url_fingerprint` actual recalculado; alias `url_fp` descartados; alias `tvg_id`/`name_group` intactos; sin huellas de dos claves |
| DM-P01 | Propiedad | Snapshots aleatorios (0..N) | Punto fijo, inyectividad, conservación de favoritos, invariantes §4.6 |
| DM-P02 | Propiedad | Permutaciones de entradas únicas | Mismo mapeo de ids (sin colisiones) |
| DM-P03 | Propiedad | Secuencias de renombrados encadenados | Solo se pierde identidad cuando no queda señal/alias; nunca fusión ambigua |
| DM-R01 | Rendimiento | Dataset 3.000/50.000 | Presupuestos §6.4 medidos y reportados p50/p95; objetivos revisados |
| DM-R02 | Rendimiento | `EXPLAIN QUERY PLAN` + `page_count`/WAL | Planes esperados; tamaño de BD/WAL en rango objetivo |
| DM-D01 | Dispositivo | Keystore real en TV Android | Envoltorio/clave operan; invalidación/reinstalación gestionada; **pendiente** |
| DM-D02 | Dispositivo | Arranque en frío, migración y guía en TV real | Tiempos/memoria/ANR dentro de objetivos; **pendiente** |

### 6.7 Matriz de rendimiento

| ID | Operación / consulta | Objetivo (no medido) | Método |
|---|---|---|---|
| PF-01 | Arranque: abrir + versión + ajustes | p95 ≤ 20 ms caliente | 100 aperturas; `Instant`; release |
| PF-02 | Lista de 3.000 canales de una fuente | p95 ≤ 50 ms | 100 iteraciones; materializar structs |
| PF-03 | Lista visible (50) / scroll | p95 ≤ 10 ms | 100 iteraciones; ventana |
| PF-04 | Guía 4 h × 50 canales | p95 ≤ 30 ms | 50 iteraciones; join completo; `EXPLAIN` |
| PF-05 | Guía 4 h × 3.000 canales | p95 ≤ 250 ms | 20 iteraciones; pico RSS; `EXPLAIN` |
| PF-06 | Detalle de programa (PK) | p95 ≤ 5 ms | 100 iteraciones |
| PF-07 | Búsqueda substring (3.000) | p95 ≤ 30 ms | 100 términos comunes/raros; `EXPLAIN` |
| PF-08 | Favoritos / recientes top 50 | p95 ≤ 10 ms | 100 iteraciones; 500/300 filas |
| PF-09 | Toggle favorito (write + commit) | p95 ≤ 15 ms | 100 iteraciones; `NORMAL` y `FULL` |
| PF-10 | Resolver URL de stream (descifrar) | p95 ≤ 2 ms | 100 iteraciones; depende de la suite |
| PF-11 | Refresco canales 3.000 (BD) | p95 ≤ 1,0 s | 10 iteraciones; altas y reemplazo; WAL |
| PF-12 | Refresco EPG 50.000 (BD) | p95 ≤ 2,5 s | 10 iteraciones; delete+insert; WAL pico |
| PF-13 | Migración v1→v2 con 3.000/50.000 | p95 ≤ 3 s | 5 iteraciones; backup + DDL + backfill + `quick_check` |
| PF-14 | Tamaño DB / WAL tras checkpoint | ≤ 40 MiB / ≤ 1 MiB | `page_count*page_size`, `ls -l`; pico de WAL |
| PF-15 | Memoria delta en refresco EPG | ≤ 64 MiB | host `ru_maxrss`; Android `dumpsys meminfo` (pendiente) |
| PF-16 | Purga de programas antiguos | p95 ≤ 500 ms | 10 iteraciones con `epg_programs_by_stop` |

## 7. Registro de riesgos

P = probabilidad; I = impacto. Estado: **Pendiente** = control decidido/implementable, sin código aún; **Aceptado** = residual aceptado por las decisiones del owner del 2026-12-25 (DAT-01…DAT-08) dentro del modelo de amenaza del MVP —aceptar no equivale a implementar ni verificar—; **No verificado** = depende de dispositivo/hardware/medición; **Mitigado** = existe control efectivo. La responsabilidad es una propuesta de fase/tarea, no una asignación en firme.

| ID | Riesgo | P | I | Mitigación | Estado | Responsable |
|---|---|---|---|---|---|---|
| R-01 | Fuga de credenciales/URLs por logs, errores, crash, Media3, SQL o `tracing` | Alta | Alto | §2.5: `SecretBox`/URL redactada, errores saneados, SQL parametrizado, sin crash reporting, tests de captura de logs; revisar logcat | Pendiente | Fase 1 / AG-003 |
| R-02 | Se cifra la URL de fuente pero quedan URLs de canal, EPG o logo con token en claro | Media | Alto | §2.2: cifrar toda URL de proveedor, incluida la URL de stream derivada de Xtream (se persiste cifrada); allowlist de columnas claras y test de escaneo | Pendiente | Fase 1 |
| R-03 | Auto Backup / D2D / OEM copia la BD o secretos; `allowBackup=false` no basta en Android 12+ | Media | Alto | `allowBackup=false` + `dataExtractionRules` + `fullBackupContent`; BD/copias fuera de backup; temporales en `no_backup`; test de manifest; exclusión o deshabilitación aceptada (D1/PRIV-01) | Aceptado; pendiente implementar y probar | Fase 1 / AG-006 |
| R-04 | Pérdida o invalidación de la KEK deja secretos ilegibles o bloquea la app | Media | Medio | Solo se cifran secretos; error tipado; flujo de reingreso; no borrar BD ni fallback a claro; probar invalidación | Pendiente | Fase 1 |
| R-05 | Backup restaurado en otra TV deja credenciales cifradas inservibles | Media | Medio | Excluir BD de backups; detectar clave ausente; pedir reingreso; export con passphrase en Fase 2 | Pendiente | Fase 1 / Fase 2 |
| R-06 | Dispositivo rooteado / OS comprometido / desbloqueado: el atacante usa la app o lee memoria/UI | Media | Alto | Límite aceptado del modelo; sin anti-tamper; no prometer protección | Aceptado como límite (Q1–Q3) | Owner / Fase 1 |
| R-07 | TV sin bloqueo seguro o sin FBE (Android 9): el dispositivo está siempre «desbloqueado» | Alta | Medio | Cifrado de campo sigue protegiendo copias offline; recomendar bloqueo si existe; evaluar en TV real; no prometer FBE | No verificado; límite aceptado (Q3) | Owner / QA |
| R-08 | Historial, favoritos y metadatos quedan en claro en el MVP | Media | Medio | Aceptado y documentado (Q2, DAT-02); sandbox + FBE + exclusión de backups; si cambia el modelo de amenaza → SQLCipher o cifrado de campos con ADR | Aceptado (Q2) | Owner / AG-007 |
| R-09 | Extracción offline del fichero | Media | Alto | Cifrado de campos secretos + Keystore; no afirmar cobertura de metadata/historial | Pendiente | Fase 1 |
| R-10 | Red: HTTP en claro, MITM, redirección con URL secreta a otro host | Media | Alto | HTTPS, Network Security Config, validación TLS, sin pinning para proveedores arbitrarios, revisar redirecciones, sin cleartext | Pendiente | Fase 1 |
| R-11 | El proveedor (o su CDN) ve credenciales, IP y hábitos | Alta | Medio | Límite aceptado por diseño; recomendar credenciales únicas/revocables; no enviar datos extra; no hay anonimato | Aceptado como límite (Q1–Q3) | Owner |
| R-12 | Cadena de suministro: crate malicioso, CVE en SQLite/SQLCipher/OpenSSL/NDK o CI | Baja | Alto | Lockfile, `cargo audit`/`deny`, SBOM, mínimo de dependencias, builds reproducibles, `debuggable=false` | Pendiente | AG-006 / Fase 1 |
| R-13 | Error criptográfico: nonce reutilizado, AAD ausente, clave reutilizada entre propósitos | Media | Alto | AES-256-GCM, CSPRNG, AAD contextual, nonce único, separación de claves, tests de manipulación y revisión | Pendiente | Fase 1 |
| R-14 | Atar la clave a autenticación/biometría rompe refresco y reproducción desatendidos; invalidación irreversible | Alta (si se elige) | Alto | No usarla en el MVP (Q3, DAT-03); si se ofrece modo bóveda, avisar de la pérdida al cambiar bloqueo | Aceptado: sin autenticación por uso | AG-007 / Owner |
| R-15 | Confiar en `setUnlockedDeviceRequired` en Android 9–15 (bugs 12–14; ≤11 no restringe simétrico) | Alta | Medio | No usarlo como control; evaluar solo en Android 15+ con pruebas | Pendiente | Fase 1 |
| R-16 | Asumir hardware-backed/StrongBox en todas las TV; claves en software sin saberlo | Alta | Medio | `getSecurityLevel()`/`isInsideSecureHardware()`; fallback TEE/software; registrar nivel; no prometer; medir en matriz | No verificado | QA / Fase 1 |
| R-17 | Migración/actualización/rekey deja datos en claro o corrompe la BD a mitad | Media | Medio | Transacciones, backup verificado, `quick_check`, checksums, tests de fallo/rollback | Pendiente | Fase 1 |
| R-18 | Rollback o borrado de filas por un atacante con escritura en la BD | Baja | Medio | Límite aceptado del modelo de amenaza del MVP; AEAD por campo no lo impide; SQLCipher tampoco evita un rollback íntegro | Aceptado como riesgo residual (Q1–Q2) | AG-007 |
| R-19 | Inyección SQL, path traversal o import malicioso (M3U/EPG/backup) | Media | Alto | Consultas parametrizadas, parsers con límites, validación de entradas, fuzz/property tests | Pendiente | Fase 1 |
| R-20 | Secretos o datos reales en repo, fixtures, capturas, CI o issues | Baja | Alto | Política AGENTS/clean-room, `.invalid`/`.test`, revisión y secret scanning automatizado en CI (`scripts/check-secrets.py`) | Mitigado (política + secret scanning básico) | Todos |
| R-21 | «Sin telemetría» se incumple por SDK/dependencia o petición oculta | Baja | Medio | SBOM, revisión de dependencias, test de allowlist de red, sin SDKs; explicar qué ve el proveedor | Pendiente | AG-006 / Fase 1 |
| R-22 | La identidad heurística fusiona canales distintos o pierde un favorito | Media | Medio | Reglas estrictas de unicidad mutua, no fusionar ante ambigüedad, tests §4 y corpus de colisiones; nivel 5 aceptado con su riesgo (Q7) | Aceptado (Q7); pendiente implementar | Fase 1 |
| R-23 | Snapshot parcial del proveedor marca bajas masivas | Media | Alto | Salvaguarda `<50 %` → `suspicious_snapshot`; no marcar bajas con snapshot parcial; umbral aceptado (Q6) | Aceptado (Q6); pendiente implementar | Fase 1 |
| R-24 | Retención/borrado incompletos (historial, tombstones, copias) | Media | Medio | Retención y borrado aceptados (Q4): tombstones sin favorito ni historial >90 días; favoritos/historial solo al eliminar la fuente con confirmación; «borrar historial» y «borrar todos los datos» | Aceptado (Q4); pendiente implementar | Fase 1 / Owner |
| R-25 | Garantías no verificadas en TV real (Keystore, Auto Backup, FBE, D2D, rendimiento) se presentan como hechos | Alta | Medio | Matriz de §1.6 y §6.5; no afirmar hasta medir; plan de emulador/TV; registrar modelo y Android | No verificado | QA / Lead |
| R-26 | Pantalla, capturas, portapapeles o notificaciones exponen secretos | Media | Medio | Enmascarar, no copiar URL completa, `FLAG_SECURE` solo en diálogos de secretos, sin secretos en notificaciones | Pendiente | AG-001 / Fase 1 |
| R-27 | `PII`/metadatos en ajustes o historial se filtran por un export o un informe de error | Media | Medio | Ajustes nunca contienen tokens; errores saneados; export Fase 2 con opt-in; borrado local | Pendiente | Fase 1 / Fase 2 |

### 7.1 Decisiones de datos aceptadas y parámetros para Fase 1

Las preguntas de producto de este anexo quedaron resueltas por la instrucción del owner del 2026-12-25, delegada en el Lead de la ola 2 ([decisiones de la ola 2](../decisions/2026-12-25-wave-2.md), DAT-01…DAT-08; respuestas 1–8 del ADR):

- **Retención (Q4, DAT-04):** aceptada la purga de tombstones solo sin favorito ni historial pasados 90 días; los canales con favorito o historial se mantienen vivos. Favoritos e historial solo se borran al eliminar la fuente, con confirmación. Historial sin TTL automático en v1 salvo acción del usuario. La UI decidirá cómo mostrar los canales no disponibles.
- **Nivel 5 (Q7, DAT-07):** aceptado `(name_key, group_key)` único en ambos lados tal cual, con el riesgo documentado de emparejar dos canales distintos con el mismo nombre y grupo si cambian URL y `tvg-id` a la vez.
- **Salvaguarda de snapshot (Q6, DAT-06):** aceptado el umbral <50 % de activos con confirmación explícita; se aborta como `suspicious_snapshot` si no la hay.
- **Renombrado completo o duplicado ambiguo (Q6, DAT-06):** se crea fila nueva antes que mover un favorito a un canal equivocado.
- **Resto de parámetros (Q8, DAT-08):** quedan aceptados como valores por defecto a validar y ajustar con mediciones en Fase 1, sin cambiar el fondo del ADR: `tvg-id` exacto vs casefold y NFKC con `unicode-normalization`; HMAC de URL y política de alias `url_fp`; `synchronous=NORMAL`/`FULL`; `quick_check` al arrancar o solo tras migración; horizonte de retención EPG, `auto_name` y prioridad entre fuentes; búsqueda `LIKE` vs FTS5; export/borrado de Fase 2; duplicados entre fuentes; retención de `channel_aliases` y `refresh_runs`; y presupuestos concretos.

## 8. Fuentes consultadas (2026-12-24)

Todas las URL se consultaron el **2026-12-24**; las versiones son la foto de esa fecha.

**Rust, SQLite y drivers**

- [`rusqlite` en crates.io](https://crates.io/crates/rusqlite) · [repositorio](https://github.com/rusqlite/rusqlite) · [README v0.44.0](https://github.com/rusqlite/rusqlite/blob/v0.44.0/README.md) · [`libsqlite3-sys` Cargo.toml](https://github.com/rusqlite/rusqlite/blob/v0.44.0/libsqlite3-sys/Cargo.toml) · [`build.rs`](https://github.com/rusqlite/rusqlite/blob/v0.44.0/libsqlite3-sys/build.rs)
- [`sqlx` en crates.io](https://crates.io/crates/sqlx) · [repositorio transact-rs/sqlx](https://github.com/transact-rs/sqlx) · [`sqlx-sqlite` Cargo.toml v0.9.1](https://github.com/transact-rs/sqlx/blob/v0.9.1/sqlx-sqlite/Cargo.toml) · [issue #3626 (SQLCipher)](https://github.com/transact-rs/sqlx/issues/3626)
- [`cargo-ndk`](https://github.com/bbqsrc/cargo-ndk) · [`cc-rs`](https://github.com/rust-lang/cc-rs) · [`openssl-src`](https://github.com/alexcrichton/openssl-src-rs)
- [`aes-gcm`](https://crates.io/crates/aes-gcm) · [`chacha20poly1305`](https://crates.io/crates/chacha20poly1305) · [`zeroize`](https://crates.io/crates/zeroize) · [`secrecy`](https://crates.io/crates/secrecy) · [`getrandom`](https://crates.io/crates/getrandom) · [`rand_core`](https://crates.io/crates/rand_core) · [`rusqlite_migration`](https://crates.io/crates/rusqlite_migration)
- [RustSec advisory DB](https://github.com/RustSec/advisory-db) · [RUSTSEC-2026-0459](https://rustsec.org/advisories/RUSTSEC-2026-0459.html) · [RUSTSEC-2026-0502](https://rustsec.org/advisories/RUSTSEC-2026-0502.html) · [RUSTSEC-2024-0363](https://rustsec.org/advisories/RUSTSEC-2024-0363.html) · [RUSTSEC-2023-0096](https://rustsec.org/advisories/RUSTSEC-2023-0096.html)
- [SQLite CVEs](https://www.sqlite.org/cves.html) · [SQLite 3.55.0 release log](https://www.sqlite.org/releaselog/3_55_0.html)

**SQLCipher**

- [Diseño](https://www.zetetic.net/sqlcipher/design/) · [API](https://www.zetetic.net/sqlcipher/sqlcipher-api/) · [repositorio](https://github.com/sqlcipher/sqlcipher) · [licencia BSD-3-Clause](https://github.com/sqlcipher/sqlcipher/blob/v4.22.0/LICENSE.md) · [CHANGELOG](https://github.com/sqlcipher/sqlcipher/blob/v4.22.0/CHANGELOG.md) · [release 4.22.0](https://github.com/sqlcipher/sqlcipher/releases/tag/v4.22.0) · [release 5.0.0-rc.1](https://github.com/sqlcipher/sqlcipher/releases/tag/v5.0.0-rc.1)
- [sqlcipher-android](https://github.com/sqlcipher/sqlcipher-android/blob/master/README.md) · [Maven metadata](https://repo1.maven.org/maven2/net/zetetic/sqlcipher-android/maven-metadata.xml) · [POM 4.22.0](https://repo1.maven.org/maven2/net/zetetic/sqlcipher-android/4.22.0/sqlcipher-android-4.22.0.pom)

**Android**

- [Android Keystore system](https://developer.android.com/privacy-and-security/keystore) · [`KeyGenParameterSpec.Builder`](https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder) · [`KeyInfo`](https://developer.android.com/reference/android/security/keystore/KeyInfo) · [`KeyProperties`](https://developer.android.com/reference/android/security/keystore/KeyProperties) · [`KeyPermanentlyInvalidatedException`](https://developer.android.com/reference/android/security/keystore/KeyPermanentlyInvalidatedException) · [`FEATURE_STRONGBOX_KEYSTORE`](https://developer.android.com/reference/android/content/pm/PackageManager#FEATURE_STRONGBOX_KEYSTORE)
- [AOSP Keystore](https://source.android.com/docs/security/features/keystore) · [File-based encryption](https://source.android.com/docs/security/features/encryption/file-based)
- [Auto Backup](https://developer.android.com/identity/data/autobackup) · [Data backup overview](https://developer.android.com/identity/data/backup) · [Behavior changes: Android 12](https://developer.android.com/about/versions/12/behavior-changes-12) · [`<application>` manifest](https://developer.android.com/guide/topics/manifest/application-element)
- [Security best practices](https://developer.android.com/privacy-and-security/security-best-practices) · [Logcat](https://developer.android.com/tools/logcat) · [`READ_LOGS`](https://developer.android.com/reference/android/Manifest.permission#READ_LOGS) · [`FLAG_SECURE`](https://developer.android.com/reference/android/view/WindowManager.LayoutParams#FLAG_SECURE)

**Documentación interna de TiviRust**

- [ADR-0001](../adr/0001-rust-first-android-host.md) · [ADR-0002](../adr/0002-ui-shell-spike.md) · [ADR-0003](../adr/0003-license.md) · [ADR-0005](../adr/0005-tivimate-as-primary-reference.md) · [Arquitectura](../architecture.md) · [Clean-room](../clean-room.md) · [Desarrollo](../development.md)

## 9. Spike de persistencia en escritorio (ola 2, 2026-12-25)

> **Alcance y límites.** Crate Rust aislado [`spikes/persistence/`](../../spikes/persistence/README.md) (con `[workspace]` y `Cargo.lock` propios; **no** es miembro del workspace raíz, no es código de producto y no entra en el SBOM). Se ejecutó en un Apple M4 Pro de escritorio (macOS 27.2.1, aarch64, 24 GiB RAM) con Rust 1.98.1, `rusqlite` 0.44.0 `bundled` (SQLite 3.55.0) y `aes-gcm` 0.11.1. **No** se probó Android/NDK, Android Keystore/TEE/StrongBox, Auto Backup/D2D, TV real, memoria/RSS, corte de energía ni `cargo audit`/`deny`. La clave es un host de prueba en memoria (`DesktopKeyHost`, KEK de 32 B, `keystore_alias=NULL`), **no Android Keystore**. Todos los datos son sintéticos (`.invalid`, marcadores `DEMO_*`, semilla `0x54565207`, reloj lógico fijo `1800000000`). Las cifras son orientativas de un host compartido y **no son cotas de producto**.

### 9.1 Qué se validó

Reproducir desde `spikes/persistence/`:

```bash
export PATH="$(rustup run 1.98.1 rustc --print sysroot)/bin:$PATH"
cargo test                          # 47 tests, sin red; BD temporales
cargo run --release --bin bench     # datos sintéticos 3.000 canales / 50.000 programas
```

- **Esquema y migraciones:** DDL v1 del anexo (18 tablas `STRICT`, índices parciales, CHECK/FK) y migración `0002` sintética (ALTER + backfill 3.000 filas + índice parcial); runner con `schema_migrations` + `PRAGMA user_version`, checksums SHA-256, backup `VACUUM INTO` verificado, `quick_check`, guardia de downgrade/`application_id`, rollback y reintento. `cargo test` → **47 passed, 0 failed** (6 unitarios, 8 de cifrado/rotación, 20 de identidad/refresco, 7 de migración/esquema, 5 de EPG/planes/escaneo/dataset y 1 smoke).
- **Cifrado de campo:** AES-256-GCM con AAD contextual (`tivirust.secret.v1\0<purpose>\0<table>\0<id>\0<field>`), nonce de 96 bits aleatorio, tag de 128 bits y HMAC-SHA-256 de huella; roundtrip, nonces únicos, manipulación de ciphertext/tag/nonce/truncado, trasplante de AAD a otra fila/purpose/clave, host erróneo o `wrapped_material=NULL` → error tipado con datos no secretos legibles; rotación de sobres y de huella; GC de huérfanos. El escaneo de BD, WAL, SHM y backup con marcadores `DEMO_*` no encuentra secretos en claro (con controles positivos de que el escaneo detecta marcadores si se insertan).
- **Identidad (nivel 5 y reglas):** niveles 1–9 con unicidad mutua; nivel 5 (`name_key`+`group_key` únicos) y ambigüedad 2×1/1×2/2×2 → fila nueva; renombrados; alias; tombstones solo con señales fuertes; duplicados exactos 2→3 y 3→2; `stream_key`/Xtream; guardia de snapshot <50 % con override; purga >90 días sin favorito ni historial; favoritos/historial no se mueven de id; borrado de fuente con cascadas.
- **EPG y consultas:** upsert por `(epg_source_id, epg_id)`, reemplazo transaccional de 50.000 programas, enlaces `auto_tvg_id` con prioridad y `manual` preservado; consultas representativas y `EXPLAIN QUERY PLAN` con las mismas constantes SQL que las funciones.

### 9.2 Medidas reales (release, host de escritorio; no TV)

Ejecución canónica: [`bench-release-20261225-101400.txt`](../../spikes/persistence/bench-results/bench-release-20261225-101400.txt); repetición de variabilidad: [`bench-release-20261225-101617-repeat.txt`](../../spikes/persistence/bench-results/bench-release-20261225-101617-repeat.txt); salida de tests: [`cargo-test-20261225.txt`](../../spikes/persistence/bench-results/cargo-test-20261225.txt). Metodología y caveats en el [README del spike](../../spikes/persistence/README.md). Percentiles nearest-rank, warm-up previo, `Instant`, `--release`; `n` entre paréntesis.

| Operación | n | p50 (ms) | p95 (ms) | p95 repetición (ms) | Presupuesto §6.4 |
|---|---:|---:|---:|---:|---|
| Instalación nueva (abrir + 0001 + 0002 + `quick_check`) | 20 | 2,122 | 3,228 | 5,803 | — |
| Import total (abrir + migrar + claves + datos + checkpoint) | 5 | 166,681 | 185,797 | 216,748 | — |
| Import canales 3.000 | 5 | 52,895 | 61,401 | 74,598 | — |
| Import EPG 3.000 canales / 50.000 programas | 5 | 99,745 | 111,211 | 132,499 | — |
| Mapeo EPG `auto_tvg_id` (2.760 enlaces) | 5 | 9,631 | 9,987 | 10,361 | — |
| Abrir BD existente + verificar esquema + leer ajuste | 100 | 0,195 | 0,242 | 0,289 | ≤ 20 ms |
| Lista de 3.000 canales (por fuente) | 100 | 0,961 | 2,780 | 3,276 | ≤ 50 ms |
| Lista de grupo (115 canales) | 100 | 0,045 | 0,048 | 0,115 | — |
| Ventana visible de 50 canales | 100 | 0,030 | 0,034 | 0,035 | ≤ 10 ms |
| Guía 4 h × 50 canales (86 filas) | 50 | 0,071 | 0,183 | 0,095 | ≤ 30 ms |
| Guía 4 h × 3.000 canales (4.831 filas) | 20 | 3,812 | 5,209 | 8,188 | ≤ 250 ms |
| Detalle de programa por PK | 100 | 0,003 | 0,003 | 0,004 | ≤ 5 ms |
| Búsqueda común `canal` (50 filas) | 100 | 0,049 | 0,055 | 0,055 | ≤ 30 ms |
| Búsqueda rara `demo 0042` (1 fila) | 100 | 0,240 | 0,459 | 0,262 | ≤ 30 ms |
| Favoritos top 50 (de 500) | 100 | 0,284 | 0,723 | 0,745 | ≤ 10 ms |
| Recientes top 50 (de 300) | 100 | 0,019 | 0,019 | 0,020 | ≤ 10 ms |
| Toggle favorito (`synchronous=NORMAL`) | 100 | 0,010 | 0,011 | 0,012 | ≤ 15 ms |
| Toggle favorito (`synchronous=FULL`, comparativa) | 30 | 0,050 | 0,069 | 0,081 | — |
| Resolver/descifrar URL de stream | 100 | 0,007 | 0,008 | 0,007 | ≤ 2 ms |
| Refresco canales 3.000 (reconciliación + sobres + commit) | 10 | 123,169 | 141,175 | 209,175 | ≤ 1,0 s |
| Refresco EPG 50.000 (delete + insert + commit) | 10 | 129,967 | 155,054 | 140,780 | ≤ 2,5 s |
| Mantenimiento: 200 tombstones + 2.000 programas caducados | 10 | 112,023 | 125,607 | 146,965 | PF-16 ≤ 500 ms (solo programas) |
| Migración v1→v2 con 3.000/50.000 (backup + DDL + backfill + `quick_check`) | 5 | 101,314 | 107,573 | 115,137 | ≤ 3 s |
| Rotación de clave de sobres (7.322 sobres; 1 ejecución) | 1 | 55,956 total | — | — | — |
| Rotación de clave de huella (4.010 canales, 598 alias `url_fp`; 1 ejecución) | 1 | 27,921 total | — | — | — |

**Lectura honesta de las cifras.**

- Todas las operaciones medidas quedan por debajo de los objetivos de §6.4 **en este host**, con margen amplio en las consultas calientes. No es una medición de TV ni de gama media: no hay presupuesto de memoria/RSS, arranque en frío, corte de energía ni parseo/red; `n` es pequeño en import/migración (p95≈máximo) y el host era compartido.
- **Variabilidad:** las dos ejecuciones finales conservadas difieren (lista 3.000 p95 2,78→3,28 ms; guía 3.000 5,21→8,19 ms; refresco 3.000 141→209 ms; `fresh install` 3,23→5,80 ms; hasta 2,4× en lista por grupo). Dos ejecuciones previas (10:10 y 10:12, antes del ajuste del check de planes; sus ficheros crudos no se conservaron, por lo que se citan solo como rango orientativo) dieron lista 3.000 p95 ~0,91–0,95 ms, guía 50 ~0,072–0,074 ms y favoritos ~0,26–0,28 ms. Las cifras son **orden de magnitud**, no garantía.
- **Tamaños:** tras import + checkpoint, BD **10.440.704 B (9,96 MiB)** (`page_size=4096`, `page_count=2549`, `freelist=0`), WAL 0 B y SHM 32.768 B (objetivo BD ≤ 40 MiB: cumplido en host); tras refrescos + mantenimiento, 11.587.584 B (11,05 MiB). Backup v1 verificado (`VACUUM INTO`) 10.088.448 B (9,62 MiB); BD migrada v2 10.395.648 B (9,91 MiB), `quick_check=ok`, 0 FK.
- **Pico de WAL antes de checkpoint:** 2.356.672 B (**2,25 MiB**) en refresco de canales y 7.976.352 B (**7,61 MiB**) en refresco EPG; tras `wal_checkpoint(TRUNCATE)` queda a 0 B. El anexo pedía medir el pico, no lo presupuestaba; supera 1 MiB y debe vigilarse en TV (espacio y tiempo de checkpoint).
- **Refresco 3.000:** iteración 1 `created=10, updated=2990, revived=0, removed=10`; iteraciones 2–10 alternan base/mutado y dan `0/2990/10/10`, `active=3000`; totales `created=10, updated=29900, revived=90, removed=100`. El mutado rota token de URL cada 10.º canal, renombra cada 15.º con offset 7 (sin solape) y sustituye los 10 últimos; los «nuevos» alternan tombstone ↔ revivido por `tvg_id`. Una primera ejecución del bench falló con `(26, 2974, 0, 26)`: era el oráculo del bench (nombre y URL cambiados a la vez en canales sin señal única), no el refresco; el motor crea fila nueva y tombstone como dice §4.3.
- **Refresco EPG:** 50.000 programas escritos por iteración y 3.000 canales EPG upsert; los rowids de programa pueden reutilizarse (no hay identidad estable en v1).
- **Mantenimiento:** por iteración purga 200 tombstones (de 300; 50 con favorito y 50 con historial se retienen), 200 sobres y 2.000 programas caducados; quedan 100 tombstones retenidos. Setup no cronometrado.
- **Rotación:** 7.322 sobres recifrados en 55,956 ms; 4.010 canales rehasheados y 598 alias `url_fp` descartados en 27,921 ms; después un refresco base da `created=0, removed=0, updated=3000`.

### 9.3 Planes reales y desviaciones respecto a §6.3

- La **lista por fuente** usa `channels_by_source_all` (también válido) en vez de `channels_active_order`; sin escaneo de tabla.
- La **búsqueda `LIKE '%term%'`** no usa `channels_active_by_name` (el `%` inicial impide el prefijo): hace `SEARCH` acotado por `source_id`/activos sobre `channels_by_source_all` + filtro `name_key LIKE`. p95 ≤ 0,46 ms con 3.000 canales → **FTS5 no hace falta en host** (pendiente TV).
- **Guía:** usa `epg_programs_window` + `channel_epg_links` PK; el `ORDER BY c.ordinal, p.start_utc` deja un `USE TEMP B-TREE FOR LAST 2 TERMS OF ORDER BY` (86 filas en 50 canales; 4.831 en 3.000). Entra en presupuesto; a revisar en TV.
- **Favoritos top 50:** el plan real es `SCAN c USING INDEX channels_active_by_group` → `SEARCH f` PK + B-tree temporal, no `SCAN favorites` + `SEARCH channels` como se esperaba en §6.3. Es un escaneo de índice sobre canales activos (500 favoritos, p95 0,72–0,75 ms, dentro de presupuesto); optimizable en TV si escala mal.
- **Recientes:** `SCAN h USING INDEX watch_history_recent` (300 filas, 0,019 ms), esperado.
- **Purga de tombstones:** `SCAN c` sobre `channels` de forma intencional en mantenimiento (fuera de la ruta caliente); purga de programas por `epg_programs_by_stop`.
- El bench **falla** si aparece cualquier paso `SCAN ` en una consulta caliente salvo los dos escaneos de índice aceptados y documentados (favoritos y recientes); detecta alias (`SCAN c`), no solo el literal `SCAN channels`. Un primer mensaje del bench que decía «ningún SCAN» era inexacto y se corrigió.

### 9.4 Ajustes que el spike sugiere al anexo (no cambian el ADR)

- **§4.2/§4.3 nivel 9:** el ejemplo 2→3/3→2 se implementa con `min(entradas, canales)` por `ordinal` dentro de la tupla idéntica; la redacción «misma cardinalidad en ambos lados» debe leerse así (los canales sobrantes quedan tombstone; las entradas sobrantes son altas).
- **§4.5 purga:** criterio implementado `last_seen_at_utc <= now − 90 días` (no `removed_at_utc`); favoritos/historial retienen el canal.
- **§5.2/§5.3:** si `quick_check` falla tras migrar, el runner deja el backup verificado y devuelve error; la **restauración automática** no está implementada (paso manual pendiente de Fase 1). `open_existing` no ejecuta `quick_check`; no hay timeout cooperativo ni concurrencia multiproceso. La migración `0002` es sintética (no es una versión publicada).
- **§6.4:** añadir la fila de import y aclarar que `channels_updated` cuenta pares activos aunque el valor no cambie (la idempotencia se comprueba por ids y `created/removed/revived`).
- **§6.5 / §1.6:** lo no verificado sigue **[NV]**: Android/NDK, Keystore/TEE/StrongBox, Auto Backup/D2D, TV real/gama media, memoria/RSS, energía, `cargo audit`/`deny`, SBOM, SQLCipher, parseo/red.

### 9.5 Evidencia y límites

- [`spikes/persistence/README.md`](../../spikes/persistence/README.md): comandos, entorno, metodología, tablas, planes y límites.
- [`bench-release-20261225-101400.txt`](../../spikes/persistence/bench-results/bench-release-20261225-101400.txt) (canónica), [`…-101617-repeat.txt`](../../spikes/persistence/bench-results/bench-release-20261225-101617-repeat.txt) (variabilidad) y [`cargo-test-20261225.txt`](../../spikes/persistence/bench-results/cargo-test-20261225.txt) (47 tests).
- `cargo build --release --bin bench` emite un warning de toolchain (`rust-objcopy` no encuentra `libLLVM.dylib`); el binario se enlaza y ejecuta. `cargo clippy --all-targets` no da errores pero sí avisos de estilo (no es gate).
- **No es código de producto:** no se añadió ninguna dependencia al workspace raíz (`Cargo.toml`/`Cargo.lock` raíz sin cambios), no se modificó el SBOM y `./scripts/check.sh` no compila el spike. La validación de producto (Keystore real, Auto Backup, rendimiento/memoria en TV, `cargo audit`/`deny`, restauración) sigue pendiente de Fase 1 / AG-006 / AG-009.
