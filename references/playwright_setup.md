# Playwright setup for headless Chromium

`scripts/export_assets.py` uses Playwright + Chromium to screenshot the cards
and emit a PDF. On most desktop Linux distros this just works; in sandboxed
environments you may hit `libgbm.so.1: cannot open shared object file`.

## Standard install (most environments)

```bash
pip install --user --break-system-packages playwright
python3 -m playwright install chromium
```

If you have `sudo` and your distro is Debian / Ubuntu derived:

```bash
sudo python3 -m playwright install-deps chromium
```

## Sandbox workaround (no sudo, missing libgbm)

Many minimal sandboxes ship without `libgbm1`. Extract a precompiled .deb into
your home directory and prepend it to `LD_LIBRARY_PATH`:

```bash
# 1. Pick a Debian/Ubuntu mirror and download a recent libgbm1 .deb, e.g.:
cd /tmp
curl -O http://ftp.debian.org/debian/pool/main/m/mesa/libgbm1_25.0.7-2_amd64.deb

# 2. Extract without root
mkdir -p libgbm_extract
dpkg-deb -x libgbm1_25.0.7-2_amd64.deb libgbm_extract

# 3. Copy the shared libraries into ~/.local/lib
mkdir -p $HOME/.local/lib
cp -r libgbm_extract/usr/lib/x86_64-linux-gnu/* $HOME/.local/lib/

# 4. Tell the dynamic loader where to find them
export LD_LIBRARY_PATH="$HOME/.local/lib:${LD_LIBRARY_PATH-}"
echo 'export LD_LIBRARY_PATH="$HOME/.local/lib:${LD_LIBRARY_PATH-}"' >> ~/.bashrc

# 5. Re-run the export
LD_LIBRARY_PATH="$HOME/.local/lib" python3 scripts/export_assets.py --html output/promo_cards.html --out-dir output
```

If you still see missing-library errors, repeat steps 1-4 for whichever lib
the error names (e.g., `libnss3`, `libatk-1.0.so.0`, `libatk-bridge-2.0.so.0`,
`libcups.so.2`, `libdrm.so.2`, `libxkbcommon.so.0`, `libxcomposite.so.1`,
`libxdamage.so.1`, `libxfixes.so.3`, `libxrandr.so.2`, `libpango-1.0.so.0`,
`libcairo.so.2`, `libasound.so.2`).

## Verifying the install

```bash
python3 -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); b=p.chromium.launch(); print(b.version); b.close(); p.stop()"
```

You should see a Chromium version like `131.0.6778.33` and no errors.
