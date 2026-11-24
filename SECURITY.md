# Security Policy

## Supported versions

Security fixes go into the latest release only.

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

## Reporting a vulnerability

Report it privately through GitHub's private vulnerability reporting: the **Security** tab of this repository, then **Report a vulnerability**. Please do not open a public issue for a vulnerability.

Include the version, the platform, the call or configuration that shows the problem, and what happens.

## Scope

The `data-fabricator` command works offline: it downloads nothing, and the only file it writes is `--output`, through a short-lived hidden file beside it. The `--config` file may come from someone else. `--output` is the caller's choice: the checks below keep it from reaching a URL or being written through a link, but it is not confined to a folder. A caller that takes it from an untrusted source must confine it first.

### `--output`

- It must be a local file path. A URL or an fsspec protocol such as `s3://` or `memory://` is refused, and pandas is only ever given an absolute path, which it never reads as a URL.
- On Windows, a `:` after the drive is refused: it names an alternate data stream or another drive, not a file.
- A symbolic link at the target is refused, and so is an existing target the process cannot write.
- The CSV is written whole to a new file beside the target, created so that nothing already there is reused, and then moved into place. A link or a second name (hard link) of the old file is replaced, never written through.
- A refusal or a failed write is logged as an error; nothing is written, and the command exits with status 1.

### Not covered

- A Windows network path (`\\server\share\out.csv`) is written like any other path, WebDAV forms such as `\\server@SSL@443\DavWWWRoot\out.csv` included. Windows may send the user's sign-in (NTLM) to that server, over SMB or HTTP(S).
- Links in the folders above the target are followed.
- `--config` values (labels and `target_label`) are written to the CSV as given.
- `fabricated_generator.generate_synthetic_data`, called from Python with an `output_file`, writes it through pandas with none of the checks above. The module is shared with CLMSynth unchanged; the command is this package's interface. A spreadsheet may run a value that begins with `=`, `+`, `-` or `@` as a formula.
