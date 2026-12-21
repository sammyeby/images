# Immich 4.0.0 security derivative

This image preserves Immich 4.0.0's UI, mobile protocol, native addon, plugins
and media tools. It rebuilds the Node server and CLI from the checksum-pinned
release archive, with the exact upstream pnpm 12.26.0 tool and a reviewed lockfile
patch. Installation disables dependency scripts before explicitly building bcrypt
and better-sqlite3. The runtime excludes npm and Corepack.

| Dependency | Version | Reason |
|---|---|---|
| Engine.IO | 6.6.13 | CVE-2026-137200 and CVE-2026-144306 |
| tar | 8.0.2 | Fixes for the Node archive library, including CVE-2026-140240 |
| ws | 7.5.14 and 8.23.1 | CVE-2026-140009 |
| fast-uri, systeminformation and Zod | 3.1.7, 5.33.16 and 4.6.7 | Patched transitive dependencies found by the production audit |
| FUTO Restic | 0.19.1-futo.3 fork with Go 1.27.5 and x/net 0.64.0 | Backup tool security fixes |

The nestjs-zod patch preserves named and nullable OpenAPI DTOs in the FUTO
Backups dependency. `make test-schema` exercises its schema generation and
collision rejection. The integration test checks the server's own API spec. The
Restic build retains the fork's disabled self-update and upstream build flags.
CI tests the replacement with offline backup, restore and repository checks.

## Runtime and verification

Run as UID/GID **1000:1000** with `/data` writable and persistent; drop all
capabilities and set no-new-privileges. Mount a writable `/cache` for the v4 server,
including when using a read-only root filesystem. Keep port 2283 behind a trusted private
reverse proxy. This image's non-root default does not provision host directories.
Use dedicated `postgresql-immich` with UID 1001; its data mount is
`/var/lib/postgresql/pgdata`. Set database/cache credentials privately.

```sh
make -C ../postgresql-immich build-local
make build-local
make test
make scan
```

`make test` uses an isolated internal network and disposable volumes. It runs the
database and bounded, non-root application, checks migrations and UI/API version,
compressed JSON login, authenticated WebSocket, mail composition, native SVG/JPEG,
upload, byte-identical original download and thumbnail generation. ML, geocoding,
maps and transcoding are disabled in the test fixture. No production data or
credentials are used. The PostgreSQL image has additional restart/restore tests. The bundled FUTO
Restic binary receives a real offline backup/restore and repository integrity
check under the same non-root and restricted-filesystem contract.

Native pnpm audits use each deployed/pruned lockfile and block HIGH/CRITICAL
findings. Unrelated docs/web development projects are not shipped or built here.
CI retains native audit reports, full image findings and a CycloneDX SBOM, and
blocks fixable HIGH/CRITICAL image findings before registry login. It transfers
the exact tested image to a separate publication job and uses a unique tag; pin
the resulting registry digest. Weekly checks do not publish automatically.

Upgrade the server and ML worker together. The v4 release supports the dedicated
PostgreSQL 17 image. See the [Immich v4 migration guide](https://immich.app/blog/v4-migration)
for application and storage changes. Keep matching database/media backups. Stop the service and retain data if the
pilot fails; after migrations/uploads, revert using a matched restore rather
than assuming an older image can read the current database. Keep source originals
until the independent backup/restore acceptance has passed.

## Maintenance and source

Review weekly scans and upstream releases. Regenerate the patch using the pinned
pnpm version and `install --lockfile-only --ignore-scripts`; review every lockfile
change. Replace the derivative with upstream once equivalent fixes pass these
runtime tests. The AGPL source is upstream's exact source plus the committed patch
and Dockerfile; preserve the license and provide these sources with distribution.

Primary sources: [upstream source](https://github.com/immich-app/immich/tree/5442733f593aea9b5e826e476fc23ec2e21408da),
[body-parser advisory](https://github.com/expressjs/body-parser/security/advisories/GHSA-27r3-jxmh-p828),
[Socket.IO advisory](https://github.com/socketio/socket.io/security/advisories/GHSA-2m8v-j782-fhvr),
[ws advisory](https://github.com/websockets/ws/security/advisories/GHSA-96hv-2xvq-fx4p),
[Brotli tracker](https://security-tracker.debian.org/tracker/CVE-2026-111497),
[Nodemailer changelog](https://github.com/nodemailer/nodemailer/blob/master/CHANGELOG.md).
