# Textures

Tool: `tools/utx.py work/gfx/utx` (1,867 inline textures, 1,809 unique, named `<key>_<offset>_<w>x<h>`). **verified** by
looking at the renders.

- Multi-texture cooked packages (`00000752.utx`, `00000765.utx`, `00029087.utx`, `00029142.utx`, etc.) place all
  `Texture` property blocks together before the first mip, followed by all mip pixel blocks sequentially in forward
  export order; `utx.py` pairs `props[k]` with `mips[k]` and restricts palette-blob matching to before the first mip.

- The PSP packages are cooked: header, names, imports, exports, then object data in load order. Export offsets are
  those of the original PC-side file, not of the stored bytes.
- Name indices are compact indices (2 bytes from 64 up).
- Inline texture: properties `USize`, `VSize` (.., `UClamp`, `VClamp`), `None`, mip count 1, compact byte count,
  pixels, u32 w, u32 h, u8 ubits, u8 vbits. 8bpp, **PSP swizzled** (16x8-byte blocks).
- Palette: separate object, `00`, compact 256, 1024 bytes RGBA. The texture's `Palette` property is an export
  reference; blobs are in the order of the Palette exports' offsets.
- Textures with 9 mips (world surfaces) have headers only in the package; their pixels were not located and are not
  extracted.
