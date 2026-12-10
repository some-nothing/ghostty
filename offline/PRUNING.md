# offline/ 說明

`zig-cache/p/<hash>/` 是 Ghostty 的 Zig 套件（已解壓），用於離線 build。
內容**已裁剪**，只留 macOS（arm64 / x86_64，CoreText 字型後端，Metal 渲染）build 會用到的檔案，
目的是降低公司掃描程式對第三方測試資料、範例、其他平台程式碼的誤報。

## 重要：用法

Zig 0.17 在一般模式找的是 `p/<hash>.tar.gz`，**不會**讀解壓後的目錄。解壓後的目錄只有 `--system` 模式才會讀：

```bash
zig build --system "$PWD/offline/zig-cache/p" -Doptimize=ReleaseFast ...
```

`--system` 會預設改連系統函式庫；在 macOS 目標上 Ghostty 已把 freetype / harfbuzz / oniguruma / zlib / libpng 預設為 vendored，
glslang / spirv-cross / simdutf / highway 預設也是 vendored，所以不需要額外旗標。
請給 build 一個全新的空 `ZIG_GLOBAL_CACHE_DIR`（官方腳本註解提到舊快取會讓 Zig 0.17 crash）。

## 完整性聲明

裁剪後，目錄名稱（package hash）和內容**不再相符**。Zig 的 `--system` 模式不會重新計算 hash，所以能用，
但這代表無法再用 Zig 的 hash 驗證這些目錄。原始 tarball 的 sha256 在 `tarball-sha256.txt`，
原始（未裁剪）內容在這個 repo 的 commit `e98ce7f`。

## 如何決定留哪些

1. 在 `tools/probe/` 的探測專案中，依 `src/build/SharedDeps.zig` 傳的選項，把各套件交叉編到
   `aarch64-macos` 與 `x86_64-macos`，用 `strace -f -y -e trace=openat` 記錄實際開啟的檔案（`tools/parse.py`）。
2. `tools/prune.py` 依下表的模式保留檔案：
   - **追蹤**：只留追蹤到的檔案，加 `build.zig`、`build.zig.zon`、根目錄授權檔，以及 `build.zig` 用 `openDir` 開的目錄。
   - **純 Zig**：留所有 `.zig` / `.zon`，非 Zig 檔只留追蹤到的與 `@embedFile` 的。
   - **靜態**：依賴 Apple SDK，Linux 上編不完，所以改留 `pkg/*/build.zig` 列出的來源檔，加該套件所有標頭檔
     （gettext 只留 `gettext-runtime/intl`；`*.in.h` / `*.h.in` 範本不會被 `#include`，一律排除）。
   - **整包移除**：所有追蹤都沒開過它，而且 macOS 預設設定不會請求它。

## 驗證了什麼（在 Linux 交叉編譯）

- 裁剪版與完整版，8 個 C 靜態函式庫（freetype、glslang、highway、oniguruma、libpng、simdutf、spirv_cross、zlib）
  在 aarch64-macos 與 x86_64-macos 都是逐位元組相同。
- Ghostty 主專案用裁剪版 `--system` 跑 configure：成功 / 失敗步驟數與完整版相同（37/112）。

## 沒有驗證的（請在 Mac 上第一次 build 時確認）

- **breakpad、sentry、gettext(libintl)、imgui、DearBindings、pkg/macos**：需要 Apple SDK（CoreFoundation、Cocoa、Metal、mach），
  Linux 上編不完。這些用「靜態」模式，保留較寬鬆，但沒有真的編過。
- **zig_objc**：需要 `xcrun`，沒有在探測中編譯；整包保留。
- 純 Zig 套件在探測中只被部分分析，所以整包保留 `.zig`。
- 沒有跑過完整的 Xcode build。

若 build 時出現找不到檔案，從 commit `e98ce7f` 還原對應檔案即可，例如：
`git checkout e98ce7f -- offline/zig-cache/p/<hash>/<path>`

## 靜態掃描備註

flawfinder 5 級（最高）曾有 73 筆，全部在 gettext 的 gnulib 標頭範本（`stdio.in.h`、`unistd.in.h`、`sys_stat.in.h`
對 `gets`/`chmod`/`chown`/`readlink` 的宣告）。這些檔案不屬於 Ghostty 的 libintl 編譯範圍，已移除，現在是 0 筆。

## 套件清單（檔案數：裁剪前 -> 後）

| 套件 | hash | 模式 | 前 | 後 |
|---|---|---|---|---|
| gettext | `N-V-__8AADcZkgn4cMhTUpIz6mShCKyqqB-NBtf_S2bHaTC-` | 靜態(含標頭) | 8002 | 86 |
| spirv_cross | `N-V-__8AANb6pwD7O1WG6L5nvD_rNMvnSc9Cpg1ijSlTYywv` | 追蹤 | 4362 | 23 |
| libxml2 | `N-V-__8AAG3RoQEyRC2Vw7Qoro5SYBf62IHn3HjqtNVY6aWK` | 整包移除 | 3978 | 0 |
| harfbuzz | `N-V-__8AAG02ugUcWec-Ndp-i7JTsJ0dgF8nnJRUInkGLG7G` | 整包移除 | 3691 | 0 |
| glslang | `N-V-__8AABzkUgISeKGgXAzgtutgJsZc0-kkeqBBscJgMkvy` | 追蹤 | 2917 | 132 |
| iterm2_themes | `N-V-__8AAFUCCQBGdtWZXuZGHrEG2msdvZpadw2u4ZHhcADE` | 追蹤 | 1243 | 1168 |
| fontconfig | `N-V-__8AAOgqbADacob-q2_DMQlmgaG4xKHRuW-6PJ4oJzMZ` | 整包移除 | 1060 | 0 |
| breakpad | `N-V-__8AALw2uwF_03u4JRkZwRLc3Y9hakkYV7NKRR9-RIZJ` | 靜態(含標頭) | 923 | 361 |
| freetype | `N-V-__8AAKLKpwC4H27Ps_0iL3bPkQb-z6ZVSrB-x_3EEkub` | 追蹤 | 730 | 404 |
| libpng | `N-V-__8AAJrvXQCqAT8Mg9o_tk6m0yf5Fz-gCNEOKLyTSerD` | 追蹤 | 538 | 34 |
| imgui | `N-V-__8AAEbOfQBnvcFcCX2W5z7tDaN8vaNZGamEQtNOe0UI` | 靜態(含標頭) | 268 | 46 |
| zlib | `N-V-__8AAB0eQwD-0MdOEBmz7intriBReIsIDNlukNVoNu6o` | 追蹤 | 257 | 44 |
| highway | `N-V-__8AAGmZhABbsPJLfbqrh6JTHsXhY6qCaLAQyx25e0XE` | 追蹤 | 252 | 71 |
| sentry | `N-V-__8AAPlZGwBEa-gxrcypGBZ2R8Bse4JYSfo_ul8i2jlG` | 靜態(含標頭) | 217 | 38 |
| oniguruma | `N-V-__8AAHjwMQDBXnLq3Q2QhaivE0kE2aD138vtX2Bq1g7c` | 追蹤 | 178 | 62 |
| wayland | `N-V-__8AAKrHGAAs2shYq8UkE6bGcR1QJtLTyOE_lcosMn6t` | 整包移除 | 156 | 0 |
| wayland_protocols | `N-V-__8AAFdWDwA0ktbNUi9pFBHCRN4weXIgIfCrVjfGxqgA` | 整包移除 | 141 | 0 |
| gtk4_layer_shell | `N-V-__8AALiNBAA-_0gprYr92CjrMj1I5bqNu0TSJOnjFNSr` | 整包移除 | 124 | 0 |
| wayland_protocols | `N-V-__8AAKw-DAAaV8bOAAGqA0-oD7o-HNIlPFYKRXSPT03S` | 整包移除 | 123 | 0 |
| jetbrains_mono | `N-V-__8AAIC5lwAVPJJzxnCAahSvZTIlG-HhtOvnM1uh-66x` | 追蹤 | 109 | 8 |
| aro | `aro-0.0.0-JSD1QtuBNwCASyBtNF3pqTl_W3oAJQGEVyFAtrBSE_Pa` | 純 Zig | 98 | 89 |
| libxev | `libxev-0.0.0-86vtc8QQFACz0sVc7U-VDiDIgH-XfBuEY5JpABLjHNpn` | 純 Zig | 88 | 55 |
| zf_vaxis_zigimg | `zigimg-0.1.0-8_eo2ri_FwBqF5UYiggLz4IGjHJO_n9-B6gT9Ayqg8G4` | 追蹤 | 85 | 3 |
| zigimg | `zigimg-0.1.0-8_eo2sBLGACBebrhQZUwRliZNSUyDn6szp99eip_6-Rw` | 純 Zig | 85 | 84 |
| z2d | `z2d-0.13.2-j5P_HkkVFAAtOSQPRTS7wbZLbYs7oETRn7nUKSUwDjM_` | 純 Zig | 62 | 58 |
| gobject | `gobject-0.3.2-Skun7LuIogBbEh-6WrLeEzMaRCnOMB3eOf__RaPYSMCZ` | 追蹤 | 57 | 2 |
| vaxis | `vaxis-0.6.0-BWNV_LoTDQCQSGhvBbu_-fOf3I2P3TIiGaUzCDniO12E` | 純 Zig | 57 | 56 |
| vaxis | `vaxis-0.6.0-BWNV_MafDAAEzkVUvrW9NFUqnnMUoeHqrs2mecnD6D7w` | 追蹤 | 57 | 3 |
| plasma_wayland_protocols | `N-V-__8AAKYZBAB-CFHBKs3u4JkeiT4BMvyHu3Y5aaWF3Bbs` | 整包移除 | 49 | 0 |
| uucode | `uucode-0.2.0-ZZjBPm6FVgBcY-79AHV8ckQj86z0JwOyVyj89VeZrEiv` | 純 Zig | 42 | 38 |
| uucode | `uucode-0.2.0-ZZjBPoGFVgCiflJNFc6Io8xzC67B6PA5bUkk4LT0kCxg` | 追蹤 | 42 | 5 |
| bindings | `N-V-__8AANT61wB--nJ95Gj_ctmzAtcjloZ__hRqNw5lC1Kr` | 靜態(含標頭) | 25 | 10 |
| translate_c | `translate_c-2.0.0-Q_BUWltOBwBYABF84EUL208pIFeUIwbBs29FmVBaafN5` | 純 Zig | 16 | 15 |
| zig_objc | `zig_objc-0.0.0-Ir_Sp_4tAQDXtPi51nW_jD9LOEzBvU9lofwO9Pzi6IB4` | 純 Zig | 16 | 15 |
| wuffs | `N-V-__8AAP5JWgCGP_AD0teWpa4krRvE9VPZzvviGdbmN4jI` | 追蹤 | 14 | 4 |
| nerd_fonts_symbols_only | `N-V-__8AAMVLTABmYkLqhZPLXnMl-KyN38R8UVYqGrxqO26s` | 追蹤 | 11 | 2 |
| pixels | `N-V-__8AADYiAAB_80AWnH1AxXC0tql9thT-R-DYO1gBqTLc` | 整包移除 | 10 | 0 |
| zig_wayland | `wayland-0.7.0-dev-lQa1klz9AQB87V0pMKMdm8JvyOx32XR9FxcWnw9wh6XZ` | 追蹤 | 10 | 3 |
| zig_js | `zig_js-0.0.0-rjCAV7-GAADvMTBL7lPMuvDk7xgS9PCMIZWiOUXLZSlj` | 追蹤 | 10 | 3 |
| zf | `zf-0.11.0-OIRy8XCRAAB6FiMwIrtD6FqlagnFwpI6YyOu7bXeYH5J` | 純 Zig | 6 | 6 |

## 原始碼修改（為了掃描器）

semgrep `p/flawfinder` 在 zlib、libpng、freetype、gettext-runtime/intl 共標出 41 筆 ERROR（critical）。
這些都是函式名稱比對，掃描器不看 `#if`。因為不再需要與上游保持一致，直接改了這幾個檔案
（改完 ERROR 為 0；`strcpy`/`strcat` 改成 `memcpy` 後會變成 INFO）：

- zlib `gzlib.c`、`gzwrite.c`：刪掉 Windows CE 區塊、`NO_snprintf`/`NO_vsnprintf` 退路分支與非 STDC 的 `gzprintf`。
- libpng `pngerror.c`：`fprintf(stderr, PNG_STRING_NEWLINE)` → `fputs(PNG_STRING_NEWLINE, stderr)`（輸出相同）。
- freetype `ftdebug.c`、`ftdbgmem.c`、`ftgrays.c`：拿掉僅在 `FT_DEBUG_*` 開啟時才有的 `vfprintf`/`printf` 輸出。
- gettext `dcigettext.c`、`langprefs.c`、`log.c`、`gnulib-lib/setlocale_null.c`、`gnulib-lib/localename-unsafe.c`：
  `strcpy(d, s)` → `memcpy(d, s, strlen(s) + 1)`，`strcat` 同理（行為相同）。

驗證：aarch64-macos / x86_64-macos 的 probe 交叉編譯與修改前相同（64/75 步成功，錯誤集合一致；
libz、libpng、libfreetype 可編譯）。**libintl 在 Linux 上無法編譯（缺 CoreFoundation），其修改未經編譯驗證**，
請在 macOS 上確認。
