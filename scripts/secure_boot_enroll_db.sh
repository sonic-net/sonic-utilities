#!/bin/bash
# Enroll the UEFI Secure Boot db certificate bundled inside a SONiC installer image
# (boot/DB.auth) into the running system's UEFI db variable.
#
# This must run BEFORE the image's CMS signature is verified (verify_image_sign.sh reads the
# verification certificate from the UEFI db via "efi-readvar -v db"). When an image is signed
# with a rotated db key, the new db certificate is not yet present in the firmware, so the
# verification would fail. Enrolling the bundled, pre-signed db update here lets the new image
# be verified and trusted without a manual key-enrollment step.
#
# Security: DB.auth is a TIME_BASED_AUTHENTICATED_WRITE update that was signed (by the KEK) at
# build time. UEFI firmware validates that signature against the already-enrolled KEK before
# applying the update, so a db certificate can only be added when it is authorized by a trusted
# KEK. An image carrying a db certificate signed by an untrusted KEK is rejected by firmware,
# the db is left unchanged, and the subsequent CMS verification still fails. This therefore
# does not bypass the secure-upgrade trust model; it implements KEK-authorized db key rotation.
#
# On any failure this logs the cause and exits non-zero; the calling script (sonic_installer)
# ignores the exit status, so a failure here still never blocks an install.

set -euo pipefail

image_file="${1:-}"
DB_GUID="d719b2cb-3d3a-4596-a3bc-dad00e67656f"
EFIVARS_DIR="/sys/firmware/efi/efivars"
DB_VAR="${EFIVARS_DIR}/db-${DB_GUID}"

log() {
    echo "secure_boot_enroll_db: $*"
}

if [ -z "$image_file" ] || [ ! -f "$image_file" ]; then
    log "ERROR: image file '${image_file}' not found"
    exit 1
fi

if [ ! -d "$EFIVARS_DIR" ]; then
    log "ERROR: efivars not available at $EFIVARS_DIR, cannot enroll db certificate"
    exit 1
fi
if ! mountpoint -q "$EFIVARS_DIR" 2>/dev/null; then
    if ! mount -t efivarfs efivarfs "$EFIVARS_DIR" 2>/dev/null; then
        log "ERROR: failed to mount efivarfs at $EFIVARS_DIR, cannot enroll db certificate"
        exit 1
    fi
fi

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT
FS_ZIP="${TMP_DIR}/fs.zip"
DB_AUTH="${TMP_DIR}/DB.auth"

# The .bin is a self-extracting archive: a shell header up to the "exit_marker" line, followed
# by a tar of the installer/ directory (which contains fs.zip), then an optional appended CMS
# signature. Strip the header, then pull installer/fs.zip out of the tar; --occurrence=1 makes
# tar stop after the first match so the trailing signature is ignored.
SHARCH_SIZE=$(sed '/^exit_marker$/q' "$image_file" | wc -c)
tail -c +$((SHARCH_SIZE + 1)) "$image_file" | tar --occurrence=1 -xO installer/fs.zip 2>/dev/null > "$FS_ZIP" || true
if [ ! -s "$FS_ZIP" ]; then
    log "image does not contain installer/fs.zip, no db certificate to enroll"
    exit 0
fi

unzip -p "$FS_ZIP" boot/DB.auth 2>/dev/null > "$DB_AUTH" || true
if [ ! -s "$DB_AUTH" ]; then
    log "image does not bundle boot/DB.auth, no db certificate to enroll"
    exit 0
fi

# Persist the db certificate shipped with the image under /host/db-auth using a unique,
# content-based name, so certificates from successive installations accumulate instead of
# overwriting each other. The file name is the certificate's sha256, so a matching name implies
# identical content; a name clash with differing content would be a hash collision and is
# treated as an error rather than silently trusting the wrong certificate.
DB_AUTH_DIR=/host/db-auth
if ! mkdir -p "$DB_AUTH_DIR"; then
    log "ERROR: failed to create $DB_AUTH_DIR"
    exit 1
fi

db_hash=$(sha256sum "$DB_AUTH" | cut -d' ' -f1)
db_dest="$DB_AUTH_DIR/DB-${db_hash}.auth"

if [ -e "$db_dest" ]; then
    if cmp -s "$DB_AUTH" "$db_dest"; then
        log "DB.auth already present at $db_dest, not copying"
    else
        log "ERROR: $db_dest already exists with different content (sha256 collision)"
        exit 1
    fi
elif cp "$DB_AUTH" "$db_dest"; then
    log "copied DB.auth to $db_dest"
else
    log "ERROR: failed to copy DB.auth to $db_dest"
    exit 1
fi

# Clear the immutable (i) attribute the kernel sets on existing Secure Boot variables so the
# variable can be written. efi-updatevar does not clear this flag itself, so it is done here.
clear_db_immutable() {
    [ -e "$DB_VAR" ] || return 0
    chattr -i "$DB_VAR" 2>/dev/null || true
}

# Print the SHA-256 fingerprints of the X.509 certificates in EFI signature list $1, one per
# line. $2 is an empty scratch directory for the extracted DER certificates.
efi_sig_list_cert_fingerprints() {
    local esl="$1"
    local work="$2"
    local cert

    [ -s "$esl" ] || return 0
    sig-list-to-certs "$esl" "$work/cert" >/dev/null 2>&1 || return 1
    for cert in "$work"/cert-*.der; do
        [ -e "$cert" ] || continue
        sha256sum "$cert" | cut -d' ' -f1
    done
}

# Succeed only when every X.509 certificate in DB.auth is already enrolled in db. Certificates
# are compared by fingerprint, so an entry enrolled with a different owner GUID still counts;
# firmware only ignores a duplicate append when the certificate and owner GUID both match. Any
# missing tool or parse error returns failure, so enrollment proceeds as before.
db_certs_already_enrolled() {
    local work cert_len auth_size header_len new_fps enrolled_fps fp

    [ -r "$DB_VAR" ] || return 1
    command -v sig-list-to-certs >/dev/null 2>&1 || return 1
    work="${TMP_DIR}/enrolled-check"
    mkdir -p "$work/new" "$work/db" || return 1

    # EFI_VARIABLE_AUTHENTICATION_2 = EFI_TIME (16 bytes) + WIN_CERTIFICATE, whose first field is
    # its little-endian 32-bit length. The EFI signature list follows it.
    cert_len=$(od -An -tu4 -j16 -N4 "$DB_AUTH" 2>/dev/null | tr -d ' \n') || return 1
    case "$cert_len" in
        ''|*[!0-9]*) return 1 ;;
    esac
    auth_size=$(wc -c < "$DB_AUTH")
    header_len=$((16 + cert_len))
    [ "$header_len" -lt "$auth_size" ] || return 1
    tail -c +$((header_len + 1)) "$DB_AUTH" > "$work/new.esl" || return 1

    # The efivarfs file starts with the 4-byte variable attributes. efivarfs does not support
    # seeking, so copy the variable before stripping them.
    cat "$DB_VAR" > "$work/db.var" || return 1
    tail -c +5 "$work/db.var" > "$work/db.esl" || return 1

    new_fps=$(efi_sig_list_cert_fingerprints "$work/new.esl" "$work/new") || return 1
    enrolled_fps=$(efi_sig_list_cert_fingerprints "$work/db.esl" "$work/db") || return 1
    [ -n "$new_fps" ] || return 1
    for fp in $new_fps; do
        grep -qx "$fp" <<< "$enrolled_fps" || return 1
    done
    return 0
}

if db_certs_already_enrolled; then
    log "db certificate already enrolled, skipping enrollment"
    exit 0
fi

# Enroll via efi-updatevar (efitools); append (-a) so existing db entries are preserved.
# efitools is installed in the SONiC image; if it is absent there is no supported way to
# apply a signed authenticated variable update here, so enrollment fails.
if ! command -v efi-updatevar >/dev/null 2>&1; then
    log "ERROR: efi-updatevar not found, cannot enroll db certificate"
    exit 1
fi

log "enrolling bundled db certificate into UEFI db"
clear_db_immutable
if ! efi-updatevar -a -f "$DB_AUTH" db; then
    log "ERROR: failed to enroll db certificate (db immutable, or its update is not authorized by an enrolled KEK)"
    exit 1
fi
log "db certificate enrolled"
exit 0
