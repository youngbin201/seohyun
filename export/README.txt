한서현 (HanSeohyun) 내보내기 파일  v1.0
========================================================

키 약 160cm / 삼각형 101,383개 / 뼈 249개 / 표정·입모양 55개 / 동작 25개


1. 뭘 열면 되나
--------------------------------------------------------
HanSeohyun.blend     블렌더용 원본 (블렌더 5.3에서 저장, 5.x에서 열 것). 텍스처가 파일 안에 들어 있음
HanSeohyun.fbx       유니티 · 언리얼 · 마야용. textures 폴더와 같은 자리에 둘 것
HanSeohyun.glb       웹(three.js) · 고도 · 블렌더 등. 텍스처까지 파일 하나에 다 들어 있음
HanSeohyun.vrm       VRM 1.0. 툰 셰이더 · 머리/끈/가슴 물리 · 표정 · 시선이 전부 들어 있음
vrma/                위 VRM에 쓰는 동작 25개
textures/            텍스처 원본 PNG

* 물리와 툰 셰이더를 바로 쓰고 싶으면 VRM (유니티는 UniVRM 필요)
* 직접 셰이더를 만들어 붙일 거면 FBX 또는 GLB


2. 옷 갈아입히기
--------------------------------------------------------
부품: Face, Hair, Body, Body_UnderHoodie, Body_UnderShorts,
      Hoodie, Shorts, Bra, Panty

기본은 후드 + 반바지를 입은 상태.
옷 밑의 피부와 면 속옷은 옷을 뚫고 나오지 않게 살짝 안쪽으로 들어가 있음.

  후드 벗기기     Hoodie 숨기기  +  모든 부품의 HoodieOff 를 1(100)로
  반바지 벗기기   Shorts 숨기기  +  모든 부품의 ShortsOff 를 1(100)로
  머리 바꾸기     Hair 숨기고 새 머리를 head 뼈에 붙이기
                  (맨 두피가 필요하면 face_albedo_bare_scalp.png 로 교체)

* .blend 는 Armature 의 Custom Properties 에서 wear_hoodie / wear_shorts 를
  0으로 내리면 위 과정이 한 번에 됨
* VRM 은 hoodieOff / shortsOff 표정을 1로 하고 옷 오브젝트를 숨기면 됨
* 새 옷을 만들 때는 HoodieOff, ShortsOff 를 1로 둔 몸 위에 만들 것


3. 표정 / 말하기 (Face 의 셰이프 키 · 블렌드셰이프)
--------------------------------------------------------
완성 표정   Expr_Smile 미소      Expr_Happy 활짝     Expr_Grin 씩 웃음
            Expr_Angry 화남      Expr_Sad 슬픔       Expr_Surprise 놀람
            Expr_Shy 부끄럼      Expr_Pout 삐짐      Expr_Cat 고양이 입
            Expr_Wink 윙크       Expr_Bored 지루함
말하기      Mouth_A 아  Mouth_I 이  Mouth_U 우  Mouth_E 에  Mouth_O 오
눈 깜빡임   Eye_Blink (양쪽)  Eye_Blink_L / Eye_Blink_R (한쪽씩)
시선        Look_L / Look_R / Look_Up / Look_Down   (L = 캐릭터 기준 왼쪽)
낱개        Eye_*, Mouth_*, Brow_*, Iris_Small  을 섞어서 새 표정 제작 가능

* 완성 표정과 말하기를 같이 쓸 때는 표정을 0.5 정도로 낮추면 입이 덜 무너짐
* Expr_Happy, Expr_Wink 는 이미 눈을 감은 표정이라 깜빡임과 겹치지 않게 할 것
* HemUp_L / HemUp_R (Hoodie) 은 앉거나 다리를 들 때 후드 밑단을 올리는 셰이프.
  들어 있는 동작에는 이미 적용돼 있고, 새 동작을 만들 때 직접 쓰면 됨

VRM 표정 이름   happy angry sad relaxed surprised / aa ih ou ee oh / blink
                추가: grin shy pout cat wink bored
                      hoodieOff shortsOff hemUpL hemUpR


4. 동작 25개 (30fps)
--------------------------------------------------------
반복   idle 기본 대기 / stand 편하게 서기 / phone 통화 / talk 이야기
       sit 앉기 / sittalk 앉아서 대화 / walk 걷기 / walkhappy 신나게 걷기
       run 달리기 / clap 박수 / cheer 환호 / sing 노래 / groove 리듬 타기
       charleston 찰스턴 / pump 팔 흔들기
한 번  hello 손 인사 / thumb 엄지 척 / puzzled 갸우뚱 / reject 손사래
       salute 경례 / fist 파이팅 / jump 점프
포즈   concept 컨셉아트 포즈 / apose / tpose

* 걷기와 달리기는 제자리 동작. 이동은 게임 코드에서
* 앉는 동작의 의자 높이는 약 42cm


5. 물리
--------------------------------------------------------
FBX / GLB / .blend 의 동작에는 머리카락, 후드 끈, 가슴의 흔들림이
이미 키프레임으로 구워져 있음. 물리 없이 재생만 해도 흔들림.

게임에서 실시간 물리(Dynamic Bone, Magica Cloth, 언리얼 Physics 등)로 바꾸려면
  1) 동작에서 hair*, string*, breast_* 뼈의 트랙을 지우고
  2) 아래 뼈부터 물리를 걸면 됨
     머리   hairBack1_1 ~ hairBack9_1 (뒷머리), hairSide1_1_L 등 (옆머리),
            hairBang1_1 ~ (앞머리), hairCheek_1_L/R, hairFly1_1 ~ (잔머리)
     끈     string_1_L / string_1_R
     가슴   breast_L / breast_R
VRM 에는 물리 설정이 이미 들어 있음.


6. 프로그램별 설정
--------------------------------------------------------
[유니티]
  Rig           Humanoid (남의 동작을 입힐 때) 또는 Generic (들어 있는 동작을 쓸 때)
  Skin Weights  Project Settings > Quality 에서 Unlimited,
                모델 Import 의 Skin Weights 는 Custom, Max Bones 8
  노말맵        *_normal 의 Texture Type 을 Normal map 으로
  sRGB          *_normal, *_orm 은 sRGB 끄기
  Face_Lines    속눈썹 · 눈썹 · 입선. 투명(Transparent) 재질로

[언리얼]
  스켈레탈 메시로 임포트. 부품을 따로 쓰려면 Combine Skeletal Meshes 끄기
  노말맵        *_normal 의 Flip Green Channel 켜기 (OpenGL 방식이라서)
  sRGB          *_orm 은 sRGB 끄기 (Masks 압축)
  Face_Lines    Translucent 또는 Masked 재질로

[공통]
  *_orm = R: 앰비언트 오클루전 / G: 러프니스 / B: 메탈릭
  FBX 에는 ORM 이 자동으로 연결되지 않으니 재질에서 직접 연결할 것
  일반 PBR 재질로 보면 웹 뷰어보다 실사풍으로 보임.
  뷰어 같은 느낌은 툰 셰이더(lilToon, MToon, UTS 등)에 albedo 를 넣어야 나옴


7. 알아둘 점
--------------------------------------------------------
* 확인한 것: 블렌더 5.3 에서 GLB · FBX · .blend 를 직접 열어 동작까지 대조,
  VRM 은 three-vrm(웹)으로 표정 · 물리 · 동작 확인
* 블렌더에서는 FBX 말고 .blend 를 쓸 것. 블렌더의 FBX 불러오기는 뼈를 자동으로
  이어 붙여서 후드 끈 끝이 몇 mm 어긋남
* 확인 못 한 것: 유니티와 언리얼은 이 작업 환경에 없어서 직접 열어보지 못했음
* 다른 곳에서 받은 동작을 FBX 에 입히면 보조 뼈(*Twist, *Half, sleeve*)는 움직이지 않음.
  그 경우 소매와 팔꿈치가 어색해지므로 VRM 을 쓰거나 보조 뼈에 스크립트를 걸 것
* 앞머리 위로 눈썹이 비쳐 보이는 효과는 웹 뷰어 전용 (VRM · FBX 에는 없음)
* VRM 의 사용 허가 정보는 이용약관(TERMS.txt)에 맞춰 적어 둠.
  VRM 에는 "문의" 항목이 없어서 정치·종교는 금지로 되어 있음


8. 이용 조건과 출처
--------------------------------------------------------
이용약관은 TERMS.txt, 한눈에 보는 표는 TERMS_summary.png
(일본어 _ja, 영어 _en. 정식 약관은 한국어판)
가져다 쓴 다른 사람의 자료는 LICENSES.txt
