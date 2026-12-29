한서현 (HanSeohyun) VRChat 아바타  v1.0
========================================================

필요한 것
--------------------------------------------------------
Unity 2022.3 (VRChat이 지정한 버전)
VRChat SDK - Avatars 3.7 이상     https://vrchat.com/home/download
lilToon 2 이상 (2.4.1 기준)       https://booth.pm/ja/items/3087170

VRChat Creator Companion(VCC)으로 아바타 프로젝트를 만들면
Unity와 SDK 버전은 자동으로 맞습니다.


설치 순서 (순서가 바뀌면 분홍색으로 보일 수 있습니다)
--------------------------------------------------------
1. VCC에서 새 Avatar 프로젝트를 만들고 엽니다.
2. lilToon을 가져옵니다.
3. UnityPackage 폴더의 .unitypackage 파일을 더블클릭해서 Import를 누릅니다.
4. Project 창의 Assets/HanSeohyun/HanSeohyun 프리팹을 Hierarchy로 끌어다 놓습니다.
5. 메뉴 VRChat SDK > Show Control Panel 에서 로그인하고 Builder 탭에서 업로드합니다.


메뉴
--------------------------------------------------------
Hoodie         후드티 켜고 끄기
Shorts         반바지 켜고 끄기
Face           표정 11개
Gesture Face   손동작으로 표정 바꾸기 켜고 끄기

후드티나 반바지를 끄면 면 속옷이 자동으로 나옵니다.

손동작 표정    주먹 화남 / 손바닥 놀람 / 검지 윙크 / 브이 활짝
               락앤롤 고양이 입 / 총 부끄럼 / 엄지 척 미소


들어 있는 것
--------------------------------------------------------
UnityPackage/   VRChat용 패키지 (프리팹, 머티리얼, 메뉴, 텍스처, FBX)
PSD/            텍스처 원본. 색, 음영, 하이라이트가 레이어로 나뉘어 있고
                UV 안내선은 숨겨 두었습니다
FittingBody/    의상 제작용 바디 (회색 타이즈를 입은 마네킹).
                아바타와 뼈 이름, 자세, 크기가 같습니다
TERMS_*         이용약관과 요약표 (한국어, 일본어, 영어)
LICENSES.txt    가져다 쓴 다른 사람의 자료


사양
--------------------------------------------------------
폴리곤        삼각형 62,307개 (속옷까지 전부 포함)
메시          7개
              Body (얼굴), Body_base (몸), Hair, Hoodie, Shorts, Bra, Panty
머티리얼      9칸 (lilToon)
PhysBone      8개 (뒷머리, 옆머리, 볼 옆 머리, 앞머리, 잔머리, 후드 끈, 가슴 양쪽)
립싱크        비셈 15개
눈            시선 움직임, 자동 깜빡임
MMD           MMD 월드용 일본어 셰이프키 이름
Write Defaults  Off
키            약 160cm
Quest/Android 지원하지 않습니다


옷 갈아입히기
--------------------------------------------------------
새 옷을 입힐 때 몸이 뚫고 나오면 아래 셰이프키를 쓰세요.

Body_base > Shrink_Hoodie   후드티 밑의 몸을 줄임 (기본 100)
Body_base > Shrink_Shorts   반바지 밑의 몸을 줄임 (기본 100)
Shorts    > Shrink_Hoodie   후드티 밑의 반바지를 줄임 (기본 100)
Hair      > HoodieOff       후드티가 없을 때의 머리 모양 (기본 0)
Hoodie    > HemUp_L, HemUp_R  앉을 때 후드 밑단을 올림 (앉으면 자동)

후드티를 완전히 빼고 다른 상의를 입히려면
  1) Hoodie 오브젝트를 끄고
  2) Body_base의 Shrink_Hoodie를 0으로, Hair의 HoodieOff를 100으로 바꾼 다음
  3) 새 옷을 입히세요. (Modular Avatar를 쓰면 편합니다)

FX 레이어의 Hoodie, Shorts가 이 값들을 바꾸므로, 직접 고친 값을 유지하려면
FX 컨트롤러에서 해당 레이어를 지우거나 새 옷에 맞게 바꾸세요.

ShoulderHelper, ElbowHelper, LowerArmTwist, HipHelper, KneeHelper는
관절이 꺼지지 않게 해 주는 보조 뼈입니다. 이름을 바꾸거나 지우지 마세요.


업데이트 기록
--------------------------------------------------------
v1.0   첫 배포
