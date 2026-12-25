#pragma description DEX header and map only (bundled dex.hexpat fails MCP export)
struct Header {
    char magic[8]; u32 checksum; u8 signature[20]; u32 file_size; u32 header_size; u32 endian_tag;
    u32 link_size; u32 link_off; u32 map_off;
    u32 string_ids_size; u32 string_ids_off; u32 type_ids_size; u32 type_ids_off;
    u32 proto_ids_size; u32 proto_ids_off; u32 field_ids_size; u32 field_ids_off;
    u32 method_ids_size; u32 method_ids_off; u32 class_defs_size; u32 class_defs_off;
    u32 data_size; u32 data_off;
};
struct MapItem { u16 type; u16 unused; u32 size; u32 offset; };
struct MapList { u32 size; MapItem list[size]; };
Header header @ 0x00;
MapList map @ header.map_off;
