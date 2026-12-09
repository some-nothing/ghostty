const std = @import("std");

pub fn build(b: *std.Build) !void {
    const target = b.standardTargetOptions(.{});
    const optimize: std.builtin.OptimizeMode = .ReleaseFast;

    const probe = b.addObject(.{
        .name = "probe",
        .root_module = b.createModule(.{
            .root_source_file = b.path("probe.zig"),
            .target = target,
            .optimize = optimize,
            .link_libc = true,
        }),
    });
    const m = probe.root_module;

    // uucode (same wiring as src/build/SharedDeps.zig)
    const cfg = b.path("ghostty_src/build/uucode_config.zig");
    const tables = b.dependency("uucode", .{ .build_config_path = cfg }).namedLazyPath("tables.zig");
    const uucode_mod = b.dependency("uucode", .{ .tables_path = tables, .build_config_path = cfg }).module("uucode");
    m.addImport("uucode", uucode_mod);
    const host_uucode = b.dependency("uucode", .{ .target = b.graph.host, .tables_path = tables, .build_config_path = cfg });
    _ = host_uucode.module("uucode");

    const ft = b.dependency("freetype", .{ .target = target, .optimize = optimize, .@"enable-libpng" = true });
    m.addImport("freetype", ft.module("freetype"));
    b.installArtifact(ft.artifact("freetype"));
    // libpng and zlib come in through freetype; build them like SharedDeps does.
    const png = ft.builder.dependency("libpng", .{ .target = target, .optimize = optimize });
    b.installArtifact(png.artifact("png"));
    const zlib = ft.builder.dependency("zlib", .{ .target = target, .optimize = optimize });
    b.installArtifact(zlib.artifact("z"));

    const oni = b.dependency("oniguruma", .{ .target = target, .optimize = optimize });
    m.addImport("oniguruma", oni.module("oniguruma"));
    b.installArtifact(oni.artifact("oniguruma"));

    const gl = b.dependency("glslang", .{ .target = target, .optimize = optimize });
    m.addImport("glslang", gl.module("glslang"));
    b.installArtifact(gl.artifact("glslang"));

    const sc = b.dependency("spirv_cross", .{ .target = target, .optimize = optimize });
    m.addImport("spirv_cross", sc.module("spirv_cross"));
    b.installArtifact(sc.artifact("spirv_cross"));

    const sentry = b.dependency("sentry", .{ .target = target, .optimize = optimize, .backend = .breakpad });
    b.installArtifact(sentry.artifact("sentry"));
    const bp = sentry.builder.dependency("breakpad", .{ .target = target, .optimize = optimize });
    b.installArtifact(bp.artifact("breakpad"));

    const simdutf = b.dependency("simdutf", .{ .target = target, .optimize = optimize, .no_libcxx = true });
    b.installArtifact(simdutf.artifact("simdutf"));
    const hwy = b.dependency("highway", .{ .target = target, .optimize = optimize });
    b.installArtifact(hwy.artifact("highway"));

    const intl = b.dependency("libintl", .{ .target = target, .optimize = optimize });
    b.installArtifact(intl.artifact("intl"));

    const imgui = b.dependency("dcimgui", .{
        .target = target,
        .optimize = optimize,
        .freetype = true,
        .@"backend-metal" = true,
        .@"backend-osx" = true,
        .@"backend-opengl3" = false,
    });
    b.installArtifact(imgui.artifact("dcimgui"));

    const wuffs = b.dependency("wuffs", .{ .target = target, .optimize = optimize });
    m.addImport("wuffs", wuffs.module("wuffs"));

    const macos = b.dependency("macos", .{ .target = target, .optimize = optimize });
    b.installArtifact(macos.artifact("macos"));

    // Pure Zig packages
    m.addImport("xev", b.dependency("libxev", .{ .target = target, .optimize = optimize }).module("xev"));
    m.addImport("z2d", b.dependency("z2d", .{ .target = target, .optimize = optimize }).module("z2d"));
    m.addImport("zf", b.dependency("zf", .{ .target = target, .optimize = optimize, .with_tui = false }).module("zf"));
    const vaxis = b.dependency("vaxis", .{ .target = target, .optimize = optimize, .external_uucode = true }).module("vaxis");
    vaxis.addImport("uucode", uucode_mod);
    m.addImport("vaxis", vaxis);

    // Embedded fonts and themes are plain data packages.
    const themes = b.dependency("iterm2_themes", .{});
    b.installDirectory(.{
        .source_dir = themes.path(""),
        .install_dir = .{ .custom = "share" },
        .install_subdir = "ghostty/themes",
        .exclude_extensions = &.{".md"},
    });
    const jb = b.dependency("jetbrains_mono", .{});
    const nf = b.dependency("nerd_fonts_symbols_only", .{});
    m.addAnonymousImport("jb_regular", .{ .root_source_file = jb.path("fonts/ttf/JetBrainsMono-Regular.ttf") });
    m.addAnonymousImport("jb_bold", .{ .root_source_file = jb.path("fonts/ttf/JetBrainsMono-Bold.ttf") });
    m.addAnonymousImport("jb_italic", .{ .root_source_file = jb.path("fonts/ttf/JetBrainsMono-Italic.ttf") });
    m.addAnonymousImport("jb_bold_italic", .{ .root_source_file = jb.path("fonts/ttf/JetBrainsMono-BoldItalic.ttf") });
    m.addAnonymousImport("jb_variable", .{ .root_source_file = jb.path("fonts/variable/JetBrainsMono[wght].ttf") });
    m.addAnonymousImport("jb_variable_italic", .{ .root_source_file = jb.path("fonts/variable/JetBrainsMono-Italic[wght].ttf") });
    m.addAnonymousImport("nf_symbols", .{ .root_source_file = nf.path("SymbolsNerdFont-Regular.ttf") });

    b.getInstallStep().dependOn(&probe.step);
}
