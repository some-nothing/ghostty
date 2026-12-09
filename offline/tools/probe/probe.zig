comptime {
    _ = @import("freetype");
    _ = @import("oniguruma");
    _ = @import("glslang");
    _ = @import("spirv_cross");
    _ = @import("wuffs");
    _ = @import("xev");
    _ = @import("z2d");
    _ = @import("vaxis");
    _ = @import("zf");
    _ = @import("uucode");
    _ = @embedFile("jb_regular");
    _ = @embedFile("jb_bold");
    _ = @embedFile("jb_italic");
    _ = @embedFile("jb_bold_italic");
    _ = @embedFile("jb_variable");
    _ = @embedFile("jb_variable_italic");
    _ = @embedFile("nf_symbols");
}
