# Standard Industrial Photo Renamer

- [English](README.md) | [中文](README.zh-Hans.md)

## Author
ichenh (physchen.com)

## Version
0.1.0

## Description
A script to standardize photo/video filenames to the format "YYYYMMDD-original_filename".  
It follows industrial-grade CLI standards with idempotency and safety.

## Dependencies
- Pillow (Install via `pip install pillow`)

## Usage

```bash
python photo_renamer.py [TARGET_DIR] [OPTIONS]
```

### Options:
- `-r, --recursive`    Recursively process subdirectories (default only processes the current directory).
- `-n, --dry-run`      Dry-run mode: Shows the planned actions without executing any changes.
- `-y, --yes`          Silent mode: Automatically confirms, no interactive prompts.
- `-v, --verbose`      Verbose mode: Outputs all file operation logs (default only shows progress bar).
- `-e, --ext <list>`    Process only specified extensions, separated by commas (e.g., -e jpg,mp4,arw).
- `-w, --rewrite`      Force rewrite: Recalculate the date for files with existing date prefixes.
- `-h, --help`         Show help information.

## Warning:
**Usage of this tool for downloading copyrighted material without permission is strictly prohibited. Users are responsible for complying with target website TOS.**

## License
MIT License
