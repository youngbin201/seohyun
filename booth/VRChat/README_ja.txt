ハン・ソヒョン（HanSeohyun）VRChatアバター  v1.0
========================================================

必要なもの
--------------------------------------------------------
Unity 2022.3（VRChat指定のバージョン）
VRChat SDK - Avatars 3.7以降      https://vrchat.com/home/download
lilToon 2以降（2.4.1で制作）      https://booth.pm/ja/items/3087170

VRChat Creator Companion（VCC）でアバタープロジェクトを作成すると、
UnityとSDKのバージョンは自動で揃います。


導入手順（順番が違うとピンク色で表示されることがあります）
--------------------------------------------------------
1. VCCで新しいAvatarプロジェクトを作成して開きます。
2. lilToonをインポートします。
3. UnityPackageフォルダの .unitypackage をダブルクリックし、Importを押します。
4. ProjectウィンドウのAssets/HanSeohyun/HanSeohyun（プレハブ）を
   Hierarchyにドラッグ＆ドロップします。
5. メニューの VRChat SDK > Show Control Panel でログインし、
   Builderタブからアップロードします。


メニュー
--------------------------------------------------------
Hoodie         パーカーのオン・オフ
Shorts         ショートパンツのオン・オフ
Face           表情 11種
Gesture Face   ハンドサインでの表情変更のオン・オフ

パーカーやショートパンツをオフにすると、綿の下着が自動で表示されます。

ハンドサイン   Fist 怒り / Open 驚き / Point ウインク / Victory 笑顔
               RockNRoll 猫口 / HandGun 照れ / ThumbsUp 微笑み


同梱物
--------------------------------------------------------
UnityPackage/   VRChat用パッケージ（プレハブ、マテリアル、メニュー、テクスチャ、FBX）
PSD/            テクスチャの元データ。色・陰影・ハイライトをレイヤー分けしています。
                UVガイドは非表示になっています
FittingBody/    衣装制作用ボディ（グレーのタイツを着たマネキン）。
                アバターとボーン名・ポーズ・サイズが同じです
TERMS_*         利用規約と一覧表（韓国語・日本語・英語）
LICENSES.txt    使用した第三者の素材


仕様
--------------------------------------------------------
ポリゴン数    △62,307（下着を含む合計）
メッシュ      7
              Body（顔）、Body_base（体）、Hair、Hoodie、Shorts、Bra、Panty
マテリアル    9スロット（lilToon）
PhysBone      8（後ろ髪、横髪、頬横の髪、前髪、アホ毛、パーカーの紐、胸の左右）
リップシンク  Viseme 15
目            視線追従、自動まばたき
MMD           MMDワールド用の日本語シェイプキー名
Write Defaults  Off
身長          約160cm
Quest/Android 非対応


衣装の着せ替え
--------------------------------------------------------
新しい衣装を着せたときに体が貫通する場合は、以下のシェイプキーを使ってください。

Body_base > Shrink_Hoodie   パーカーの下の体を縮める（初期値 100）
Body_base > Shrink_Shorts   ショートパンツの下の体を縮める（初期値 100）
Shorts    > Shrink_Hoodie   パーカーの下のショートパンツを縮める（初期値 100）
Hair      > HoodieOff       パーカーなしのときの髪の形（初期値 0）
Hoodie    > HemUp_L, HemUp_R  座ったときにパーカーの裾を上げる（座ると自動）

パーカーを外して別のトップスを着せる場合
  1) Hoodieオブジェクトをオフにします。
  2) Body_baseのShrink_Hoodieを0、HairのHoodieOffを100にします。
  3) 新しい衣装を着せます。（Modular Avatarを使うと便利です）

FXレイヤーのHoodieとShortsがこれらの値を変更します。手動で変えた値を保ちたい場合は、
FXコントローラーの該当レイヤーを削除するか、新しい衣装に合わせて変更してください。

ShoulderHelper、ElbowHelper、LowerArmTwist、HipHelper、KneeHelperは
関節のつぶれを防ぐ補助ボーンです。名前の変更や削除はしないでください。


更新履歴
--------------------------------------------------------
v1.0   公開
