# Running the director prompts in a cloud container

Checked December 2026 on a 4-core container with no GPU. Read this before starting a prompt from
[director-prompts.md](director-prompts.md).

| Prompts | State | Why |
|---|---|---|
| 13 | Built | See `../examples/swiss-chronometer/` |
| 08, 17 | Good fit | 2D, no GPU needed |
| 05, 07, 15, 16 | Works, slow capture | WebGL runs in software: about 0.8 s per 1080x1920 frame for a simple scene. 60fps playback cannot be confirmed here |
| 02, 18 | Heavy | Same limit, with dense particles or 200K instances. 18's frame-time target needs a real GPU |
| 06, 14 | Works, slow render | `pip install bpy==5.2.2` (Python 3.13) runs without the Blender app. CPU only: plan minutes per finished frame |
| 04, 09 | Needs a GPU | 256 spp path tracing; no WebGPU adapter in this container |
| 03 | Needs access | Real 3D building tiles come from an online service, usually with a token |
| 10, 11, 12 | Needs the user's machine | GPU simulation; Blender MCP needs the open Blender app; MMAudio downloads model weights |

- **Licence, 01:** LYGIA 1.4.1 is noncommercial, with a 30-day commercial trial. For client work, write the shaders by hand or buy a licence.
- **Licence, 12:** check the MMAudio model weights' licence before client work. Not verified here.
- **Fact, 03:** sunrise lights the eastern facades, not the western ones.
- **Versions:** pin `three@0.187`. The current release is 0.188, and `postprocessing` 6.39 does not accept it.
