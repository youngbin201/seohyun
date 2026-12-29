Han Seohyun (HanSeohyun) Model Data  v1.0
========================================================

Height about 160 cm / 101,383 triangles / 249 bones / 55 expression and mouth shapes /
25 motions
For VRChat, please use HanSeohyun_VRChat.zip instead.

Files
--------------------------------------------------------
HanSeohyun.vrm     VRM 1.0 with toon shader, spring bones, expressions and eye look.
                   Use this for streaming software (Unity needs UniVRM)
HanSeohyun.fbx     For Unity, Unreal and Maya. Keep it next to the textures folder
HanSeohyun.glb     For the web, Godot and others. One file including textures
HanSeohyun.blend   For Blender 5.x
vrma/              25 motions for the VRM file
textures/          Textures (PNG). *_orm is R: AO / G: roughness / B: metallic

Taking the outfit off
--------------------------------------------------------
Hoodie     Hide Hoodie and set the shape key HoodieOff to 100 on every part
Shorts     Hide Shorts and set the shape key ShortsOff to 100 on every part
In the VRM file, set the expression hoodieOff / shortsOff to 1 and hide the outfit.

Expressions (shape keys of Face)
--------------------------------------------------------
Expr_Smile  Expr_Happy  Expr_Grin  Expr_Angry  Expr_Sad  Expr_Surprise
Expr_Shy  Expr_Pout  Expr_Cat  Expr_Wink  Expr_Bored
Mouth: Mouth_A  Mouth_I  Mouth_U  Mouth_E  Mouth_O    Blinking: Eye_Blink

Notes
--------------------------------------------------------
- Not yet checked in Unity or Unreal. Checked in Blender and on the web (three-vrm).
- Normal maps are in OpenGL format. Turn on Flip Green Channel in Unreal.
- With other motions on the FBX, the helper bones (*Twist, *Half, sleeve*) do not move.

See TERMS_en.txt for the terms of use, TERMS_summary_en.png for the table, and
LICENSES.txt for third-party material.
