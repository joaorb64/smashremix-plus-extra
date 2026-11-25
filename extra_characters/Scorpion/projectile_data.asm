// Generated from editable ScorpionProjectileSource meshes.
scope ScorpionProjectileData {
    OS.align(16)
    file_ptr:; dw attributes
    attributes:
    dw nodes, 0, 0, 0
    dh 0,0,0,0,0,0
    dh 80,0,-80,80
    dw 0x00F02D00, 0x00014050, 0x0060E11C, 0x00000000
    dw 0,0,0
    OS.align(16)
    nodes:
    dw 0, head_display
    float32 0,0,0, 0,0,0, 1,1,1
    dw 1, rope_display
    float32 0,0,0, 0,0,0, 1,1,1
    dw 18,0
    float32 0,0,0, 0,0,0, 1,1,1
    OS.align(16)
    head_vertices:
    dh -70,-8,0,0,0,0
    db 184,196,209,255
    dh -35,0,35,0,0,0
    db 184,196,209,255
    dh -35,0,-35,0,0,0
    db 184,196,209,255
    dh 30,0,23,0,0,0
    db 184,196,209,255
    dh 140,0,0,0,0,0
    db 184,196,209,255
    dh 30,0,-23,0,0,0
    db 184,196,209,255
    head_display:
    dw 0xE7000000,0
    dw 0xD7000000,0
    dw 0xD9FDFFFF,0x00000005
    dw 0xFCFFFFFF,0xFFFE793C
    dw 0x0100600C, head_vertices
    dw 0x05000206,0
    dw 0x05000608,0
    dw 0x0500080A,0
    dw 0x05000A04,0
    dw 0x05000602,0
    dw 0x05000806,0
    dw 0x05000A08,0
    dw 0x0500040A,0
    dw 0xDF000000,0
    OS.align(16)
    rope_vertices:
    dh 0,-6,0,0,0,0
    db 112,64,24,255
    dh -100,-6,0,0,0,0
    db 112,64,24,255
    dh -100,6,0,0,0,0
    db 112,64,24,255
    dh 0,6,0,0,0,0
    db 112,64,24,255
    rope_display:
    dw 0xE7000000,0
    dw 0xD7000000,0
    dw 0xD9FDFFFF,0x00000005
    dw 0xFCFFFFFF,0xFFFE793C
    dw 0x01004008, rope_vertices
    dw 0x05000204,0
    dw 0x05000406,0
    dw 0xDF000000,0
}
