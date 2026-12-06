# 3D characters from generated designs

For a unified 3D look (characters and world in one renderer). A chain that worked on one consumer GPU; keep its scripts and a test report in the project repo:

1. **Four-view sheet** with GPT Image (front, back, the character's left and right; rules in `image-generation`).
2. **Shape**: Hunyuan3D-2mv (multi-view, shape only, ~10 GB VRAM peak, ~90 s), fed the four views. Four views clearly beat front+back (face, profile depth, hands, fewer stray straps). Pin `transformers==4.51.3` / `diffusers==0.33.1` (5.x renamed DINOv2 keys); install the torch build that matches the GPU generation (the newest consumer cards need the newest CUDA build). Skip its paint/texture stage: it needs compiled CUDA extensions and far more VRAM than the shape stage.
3. **Texture**: decimate to ~60k faces, project the four views fitted to the mesh silhouette, blend by facing direction. ~30% of the surface (top of the head, armpits, the inside of garments) is seen by no view; expect grey there.
4. **Toon**: EEVEE, Shader to RGB + constant 3-step ramp on the baked colour, custom smoothed normals (raw AI normals give speckled shadow islands), forward-bent ellipsoid normals on the face, cast shadows off, inverted-hull ink outline as a separate object (none on the face).
5. **Rig**: a skeleton fitted from the mesh shape with Rigify bone names, plus cloth and hair chains; automatic weights, then pull hair weights off the face.
6. **Move**: a short action, render frames on the GPU machine, then encode the MP4 and a contact sheet with ffmpeg.

What to expect and fix next:

- Full body and the front face read as the design; the 3/4 face fails because the generated head is a shallow mask fused into one hair shell, so the front drawing looks pasted on. Texturing can't fix that; build the head separately (VRoid/VRM-style head or modelled, hair as separate pieces). Hands come out fused: use stock rigged hands, hidden inside gloves where the design allows.
- Views with painted shading flatten the cel split; project flat-colour unshaded views instead.
- Be upfront about the realistic ceiling: game-cutscene quality from scripts; illustration-level polish needs hand work in Blender.
- Tools looked at: Charakuru (illustration → VRM: separate head and body meshes, base-body weight transfer), VRM Add-on for Blender, StdGEN (body/clothes/hair layers), AssetFurnace, UniRig, HY-Motion (text → motion), GVHMR (video → motion).
