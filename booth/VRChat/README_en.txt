Han Seohyun (HanSeohyun) VRChat Avatar  v1.0
========================================================

What you need
--------------------------------------------------------
Unity 2022.3 (the version VRChat specifies)
VRChat SDK - Avatars 3.7 or later    https://vrchat.com/home/download
lilToon 2 or later (made for 2.4.1)  https://booth.pm/ja/items/3087170

If you create an avatar project with the VRChat Creator Companion (VCC), the Unity
and SDK versions are set for you.


How to install (in a different order the avatar may show up pink)
--------------------------------------------------------
1. Create a new Avatar project in VCC and open it.
2. Import lilToon.
3. Double-click the .unitypackage file in the UnityPackage folder and press Import.
4. Drag the prefab Assets/HanSeohyun/HanSeohyun from the Project window into the
   Hierarchy.
5. Open VRChat SDK > Show Control Panel, sign in, and upload from the Builder tab.


Menu
--------------------------------------------------------
Hoodie         Hoodie on / off
Shorts         Shorts on / off
Face           11 expressions
Gesture Face   Changing expressions by hand gesture on / off

Plain cotton underwear appears by itself when the hoodie or the shorts are off.

Gestures       Fist: Angry / Open: Surprise / Point: Wink / Victory: Happy
               RockNRoll: Cat / HandGun: Shy / ThumbsUp: Smile


Contents
--------------------------------------------------------
UnityPackage/   Package for VRChat (prefab, materials, menu, textures, FBX)
PSD/            Texture sources, with color, shading and highlights on separate
                layers. The UV guide layer is hidden
FittingBody/    Body for making outfits (a mannequin in gray tights). Same bone
                names, pose and size as the avatar
TERMS_*         Terms of use and summary tables (Korean, Japanese, English)
LICENSES.txt    Third-party material


Specifications
--------------------------------------------------------
Polygons      62,307 triangles (everything included, underwear too)
Meshes        7
              Body (face), Body_base (body), Hair, Hoodie, Shorts, Bra, Panty
Materials     9 slots (lilToon)
PhysBones     8 (back hair, side hair, hair by the cheeks, bangs, stray hairs, hoodie
              strings, left and right breast)
Lip sync      15 visemes
Eyes          Eye look, automatic blinking
MMD           Japanese shape key names for MMD worlds
Write Defaults  Off
Height        about 160 cm
Quest/Android Not supported


Changing outfits
--------------------------------------------------------
If the body pokes through a new outfit, use these shape keys.

Body_base > Shrink_Hoodie   Shrinks the body under the hoodie (default 100)
Body_base > Shrink_Shorts   Shrinks the body under the shorts (default 100)
Shorts    > Shrink_Hoodie   Shrinks the shorts under the hoodie (default 100)
Hair      > HoodieOff       Shape of the hair without the hoodie (default 0)
Hoodie    > HemUp_L, HemUp_R  Lifts the hoodie hem when sitting (automatic)

To replace the hoodie with another top:
  1) Turn off the Hoodie object.
  2) Set Shrink_Hoodie on Body_base to 0 and HoodieOff on Hair to 100.
  3) Put on the new outfit. (Modular Avatar makes this easier.)

The Hoodie and Shorts layers of the FX controller change these values. To keep your
own values, delete those layers or adapt them to the new outfit.

ShoulderHelper, ElbowHelper, LowerArmTwist, HipHelper and KneeHelper are helper bones
that keep the joints from collapsing. Please do not rename or delete them.


Update history
--------------------------------------------------------
v1.0   First release
