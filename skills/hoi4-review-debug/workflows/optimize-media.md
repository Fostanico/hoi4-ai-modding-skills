# Media footprint optimization

Optimize by **actual HOI4 consumer** and measured size, never by file extension alone.

## 1. Inventory before converting

Run `scripts/audit-media-footprint.ps1` (or reuse Mod Doctor `-AuditMedia` if already run; don't run both). Check byte totals by extension, DDS formats/mips, and candidate unreferenced files. Only pass `-FindDuplicates` when deduplicating. Remember flags, achievements, music themes, and generated sprite names can be discovered implicitly—an absent text hit is not permission to delete.

For audio, inspect actual codec, sample rate, channels, bitrate, duration, and attached streams (`ffprobe`); `.ogg` alone does not tell Vorbis from Opus.

## 2. Keep a rollback point

Make a clean Git commit/tag before bulk conversions or deletions and keep temporary files/originals outside the release mod.

## 3. Respect consumer format rules

Keep **DDS** unless the exact consumer is verified to accept PNG:
- loading and frontend backgrounds (HOI4 1.19.2 runtime testing confirmed loading-screen PNGs fail even with identical pixels);
- 3D model materials, normal/specular maps, cubemaps, mipmapped textures, or engine-discovered filenames.

Generic 2D sprites with explicit `texturefile` paths are safe candidates for PNG comparison. Note that DXT1/DXT5 DDS can be smaller on disk and uses far less GPU memory (~4–8 bpp) than PNG (24–32 bpp decoded).

For **audio**: HOI4 1.19.2 runtime testing showed Ogg Opus can work on the main menu while failing in the in-game music player. Keep station tracks as **44.1 kHz Ogg Vorbis** unless the exact target consumer proves otherwise.

## 4. Convert safely in a temp folder

Never overwrite originals during experiments:
- **Images:** preserve dimensions, alpha, and pixels; verify decoded pixel equality directly (no extra hash pass); keep the result only if smaller and consumer-safe.
- **Audio:** transcode from lossless source when available, strip cover art/extra streams, keep intended channel layout, verify full decode and single audio stream, and check actual byte savings (`q` values are not fixed bitrates).

## 5. Apply and verify

Move accepted files, update exact GFX/GUI/music paths (watch case sensitivity), and search for stale paths. Group changes by consumer class so a failed runtime check is easy to revert. Run `validate-hoi4.ps1`, `git diff --check`, and follow `test-mod.md` when in-game verification is needed (testing loading screens, UI sprites, and both main-menu + in-campaign music playback independently).
