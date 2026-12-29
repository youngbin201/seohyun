ハン・ソヒョン（HanSeohyun）モデルデータ  v1.0
========================================================

身長 約160cm / 三角形 101,383 / ボーン 249 / 表情・口の形 55 / モーション 25
VRChatで使う場合は HanSeohyun_VRChat.zip をご利用ください。

ファイル
--------------------------------------------------------
HanSeohyun.vrm     VRM 1.0。トゥーンシェーダー、揺れもの、表情、視線の設定済み。
                   配信ソフトなどで使う場合はこちら（UnityではUniVRMが必要）
HanSeohyun.fbx     Unity・Unreal・Maya用。texturesフォルダと同じ場所に置いてください
HanSeohyun.glb     Web・Godotなど。テクスチャを含む1ファイル
HanSeohyun.blend   Blender 5.x用
vrma/              上のVRMで使うモーション 25種
textures/          テクスチャ（PNG）。*_orm は R:AO / G:ラフネス / B:メタリック

衣装を脱がせる
--------------------------------------------------------
パーカー           Hoodieを非表示にし、全パーツのシェイプキー HoodieOff を100に
ショートパンツ     Shortsを非表示にし、全パーツのシェイプキー ShortsOff を100に
VRMでは表情 hoodieOff / shortsOff を1にして、衣装を非表示にします。

表情（Faceのシェイプキー）
--------------------------------------------------------
Expr_Smile  Expr_Happy  Expr_Grin  Expr_Angry  Expr_Sad  Expr_Surprise
Expr_Shy  Expr_Pout  Expr_Cat  Expr_Wink  Expr_Bored
口：Mouth_A  Mouth_I  Mouth_U  Mouth_E  Mouth_O    まばたき：Eye_Blink

注意
--------------------------------------------------------
・UnityとUnrealでの表示は未確認です。BlenderとWeb（three-vrm）で確認しました。
・ノーマルマップはOpenGL形式です。Unrealでは Flip Green Channel をオンにしてください。
・FBXに他のモーションを使うと補助ボーン（*Twist, *Half, sleeve*）は動きません。

利用規約は TERMS_ja.txt、一覧表は TERMS_summary_ja.png、
第三者の素材は LICENSES.txt をご確認ください。
