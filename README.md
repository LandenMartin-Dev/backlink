# backlink
A list of rules to reconstruct a json or xml file!

`backlink` makes a `.blk` file next to any `.json` / `.yaml` target. Each change is stored as a timestamped operation, so you can reconstruct the file's state at any point in time without a database!

## Install

```bash
git clone <repo> && cd backlink
bash install.sh
PREFIX=/usr/local sudo ./install.sh
```

Requires Python 3.9+, linux, and the libs in `requirements.txt`.

## Usage

```text
backlink --record      / -r <target> [--accuracy N | -a N] [--output PATH | -o PATH]
backlink --reconstruct / -w <target> [--time TS    | -t TS] [--output PATH | -o PATH]
```

### Record

```bash
backlink -r config.yaml -a 5
```

Polls `config.yaml` five times per second.

### Reconstruct

```bash
backlink -w config.yaml
```

How to reconstruct at a specific time:

```bash
backlink -w config.yaml -t 1700000000
```

### Send output to a file

```bash
backlink -w config.yaml -o snapshot.json
```