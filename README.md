# Fujitsu iRMC S2 Advanced Pack license key generator

[Русская версия](README.ru.md)

Generates a license key for **Fujitsu PRIMERGY iRMC S2** remote management controllers
(Advanced Video Redirection / Remote Storage).

Tested on: **PRIMERGY TX150 S7 (D2759), iRMC S2 firmware 5.78A (base V3.10A8P2)**.

```
$ python3 gen_key.py
3DNM-YN37-YE2O-6EIZ-2T3I-OAFH-RE
```

Paste the key into the iRMC web UI: **iRMC S2 Information → License Key → Upload**.
After reload the page shows *"You do have a valid permanent license key installed"*,
and **Video Redirection** / **Remote Storage** appear in the menu.

## Requirements

```
pip install pycryptodome
```

## Usage

```sh
python3 gen_key.py                       # default: permanent Advanced Pack, stock X/T
python3 gen_key.py --x <hex> --t <hex>   # other firmware / model, see below
```

Options: `--duration`, `--mask1`, `--mask2`, `--id` (see "Key format").

## How it works

A license key is **base32** (RFC 4648 alphabet `A-Z2-7`, hyphens are ignored when
entering) of a 16-byte ciphertext:

| field  | bytes | meaning |
|--------|-------|---------|
| magic  | 0-3   | `"SE01"` |
| duration | 4-7 | u32 LE, added to the controller's time counter: `expiry = duration + now + 1` (`0xFFFFFFFF` = revoke) |
| mask1  | 8-9   | u16 LE — features valid while not expired |
| mask2  | 10-11 | u16 LE — permanent features (no expiry check) |
| id     | 12-15 | u32 LE — arbitrary license id |

Bit 0 of `mask2` enables the Advanced Pack permanently. (`mask2 = 0xFFFF` works.)

Cipher: **AES-128-CBC**, padding disabled, fixed IV `00000000000000000000000009080706`.

AES key = first 16 bytes of `HMAC-SHA1(key = X, msg = T repeated 4× (64 bytes))`, where

* `T` (16 bytes) = `"SE000001"` + `01 01` + 4 bytes from the firmware image descriptor + 2 bytes:
  with the descriptor at file offset `0x48` of the iRMC firmware image, it is
  `image[0x48+0x5c : 0x48+0x60]` and `image[0x48+0x53 : 0x48+0x55]`.
  For 5.78A / TX150 S7 this gives `5345303030303031010180280000ffff` (`"SE000001" 01 01 80 28 00 00 FF FF`).
* `X` (16 bytes) is the value at ConfigSpace offset `0x10C7`. On a stock unit it is
  `01 02 03 04` repeated 4 times.

## Other models / firmware

1. `T`: take the firmware image for your model and read the same descriptor fields
   (descriptor at image offset `0x48` = the `SE000001` header block).
2. `X`: export a BMCCLONE dump from the controller
   (iRMC web → *Save iRMC S2 Firmware settings* → binary format, tick **NVCFG data**),
   then read 16 bytes at dump offset `0x10F9` (= 0x10C7 + 0x32; anchor: the System GUID
   from ConfigSpace[0x1114] sits at 0x1146 in the same dump).
3. `python3 gen_key.py --x <X hex> --t <T hex>`

## Notes

* The license is stored in the controller's flash and survives reboots.
* iRMC S2 is EOL; the Advanced Pack is no longer sold by Fujitsu.
  Use only on hardware you own. Provided as-is, no warranty.
