# Security Policy

## Supported versions

Security fixes go into the latest release.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Report it through GitHub's private vulnerability reporting.

## Scope

The `data-fabricator` command works offline and writes `--output` through a temporary directory beside the target.

### `--output`

- It must be a local file path. A URL or an fsspec protocol such as `s3://` or `memory://` is refused,
  and pandas is only given an absolute path, which it never reads as a URL.
- On Windows, a `:` after the drive is refused: it names an alternate data stream or another drive, not a file.
- A symbolic link at the target is refused, and so is an existing target the process cannot write.
- The command writes the full CSV in a newly created temporary directory beside the target and then moves it into place.
  A link or a second name (hard link) of the old file is replaced.
- A refusal or a failed write is logged as an error; nothing is written, and the command exits with status 1.

### Not covered

- A Windows network path (`\\server\share\out.csv`) is written like any other path, WebDAV forms such
  as `\\server@SSL@443\DavWWWRoot\out.csv` included. Windows may send the user's sign-in over SMB or HTTP(S).
- Links in the folders above the target are followed.
- `fabricated_generator.generate_synthetic_data`, called from Python with an `output_file`, writes it directly through
  pandas. A spreadsheet may run a value that begins with `=`, `+`, `-` or `@` as a formula.
