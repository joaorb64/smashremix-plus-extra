// Hook.asm
if !{defined __HOOK__} {
define __HOOK__()
print "included Hook.asm\n"

include "../src/OS.asm"

// @ Description
// OS.patch_start for Smash Remix's own code and tables. Imports are assembled after Remix's source, so what
// they write here replaces it, and src/ (generated on every build) doesn't have to be edited.
scope Hook {
    // @ Description
    // Starts a patch at an address in expansion RAM. End it with OS.patch_end()
    // @ Arguments
    // address - address to patch, usually a label of Remix's plus an offset
    macro start(address) {
        evaluate hook_origin({address} - pc() + origin())
        OS.patch_start({hook_origin}, {address})
    }

    // @ Description
    // Stops the build if the code between two labels doesn't have the size it had when the hook was written:
    // Remix (or the appender) changed it, and the offsets next to it have to be checked.
    // @ Arguments
    // from, to - labels
    // size - expected distance
    macro expect(from, to, size) {
        if ({to} - {from}) != {size} {
            error "Hook: Remix's code changed near {from}. Check the hooks on it"
        }
    }
}

} // __HOOK__
