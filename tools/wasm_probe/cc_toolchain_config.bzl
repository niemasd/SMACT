load(
    "@rules_cc//cc:cc_toolchain_config_lib.bzl",
    "action_config",
    "tool",
    "tool_path",
)
load("@rules_cc//cc:action_names.bzl", "ACTION_NAMES")
load("@rules_cc//cc/common:cc_common.bzl", "cc_common")
load(
    "@rules_cc//cc/toolchains:cc_toolchain_config_info.bzl",
    "CcToolchainConfigInfo",
)

def _impl(ctx):
    return cc_common.create_cc_toolchain_config_info(
        ctx = ctx,
        toolchain_identifier = "debian-emscripten-3.1.69",
        host_system_name = "local",
        target_system_name = "wasm32-unknown-emscripten",
        target_cpu = "wasm",
        target_libc = "emscripten",
        compiler = "emscripten",
        abi_version = "unknown",
        abi_libc_version = "unknown",
        builtin_sysroot = "/usr/share/emscripten/cache/sysroot",
        cxx_builtin_include_directories = [
            "/usr/share/emscripten/cache/sysroot/include",
            "/usr/share/emscripten/cache/sysroot/include/c++/v1",
            "/usr/share/emscripten/cache/sysroot/include/compat",
            "/usr/share/emscripten/cache/sysroot/include/fakesdl",
            "/usr/lib/llvm-19/lib/clang/19/include",
        ],
        action_configs = [
            action_config(
                action_name = ACTION_NAMES.c_compile,
                enabled = True,
                tools = [tool(path = "/usr/bin/emcc")],
            ),
            action_config(
                action_name = ACTION_NAMES.cpp_compile,
                enabled = True,
                tools = [tool(path = "/usr/bin/em++")],
            ),
            action_config(
                action_name = ACTION_NAMES.cpp_link_executable,
                enabled = True,
                tools = [tool(path = "/usr/bin/em++")],
            ),
        ],
        tool_paths = [
            tool_path(name = "ar", path = "/usr/bin/emar"),
            tool_path(name = "cpp", path = "/bin/false"),
            tool_path(name = "gcc", path = "/usr/bin/em++"),
            tool_path(name = "gcov", path = "/bin/false"),
            tool_path(name = "ld", path = "/usr/bin/em++"),
            tool_path(name = "nm", path = "/bin/false"),
            tool_path(name = "objdump", path = "/bin/false"),
            tool_path(name = "strip", path = "/bin/false"),
        ],
    )

cc_toolchain_config = rule(
    implementation = _impl,
    attrs = {},
    provides = [CcToolchainConfigInfo],
)
