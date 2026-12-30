# 한서현 3D 캐릭터

회색 후드티와 검정 반바지를 입은 21살 대학생, 애니메이션풍 게임용 3D 캐릭터입니다. 몸을 먼저 만들고 그 위에 옷을 입힌 구조라서 후드티, 반바지, 머리를 따로 벗기고 바꿀 수 있습니다. 완성 모델(VRM·FBX·GLB·blend), 텍스처, 동작 25개, 모델을 만드는 파이썬 소스, 웹 뷰어가 들어 있습니다.

## 기본 의상

![기본 의상, 정면부터 뒷면까지](preview/outfit.jpg)

## 속옷 차림 (인체 확인용)

후드티와 반바지를 벗기면 나오는 면 브라와 팬티입니다. 비율, 쇄골과 어깨, 허리와 골반, 다리 흐름을 볼 때 씁니다.

![면 속옷 차림, 정면부터 뒷면까지](preview/underwear.jpg)

## 얼굴과 표정

![정면, 반측면, 옆모습, 아래에서, 위에서](preview/face.jpg)

![미소, 활짝, 씨익, 화남, 시무룩, 깜짝, 부끄, 삐짐, 냥, 윙크](preview/expressions.jpg)

## 동작

![컨셉 포즈, 걷기, 달리기, 손 인사, 앉기, 엄지 척, 환호, 신나게 걷기, 노래, 경례](preview/poses.jpg)

## 완성 모델 (`export/`)

키 약 160cm, 삼각형 101,383개, 뼈 249개, 표정·입모양 55개, 동작 25개

| 파일 | 언제 쓰나 |
|---|---|
| `HanSeohyun.vrm` | VRM 1.0. 툰 셰이더, 머리·끈·가슴 물리, 표정, 시선이 다 들어 있음. 유니티는 UniVRM 필요. 동작은 `vrma/`에 따로 있음 |
| `HanSeohyun.fbx` | 유니티·언리얼·마야에서 셰이더를 직접 붙일 때. `export/textures/`와 같은 자리에 둘 것 |
| `HanSeohyun.glb` | 웹, 고도. 텍스처까지 파일 하나에 다 있음 |
| `HanSeohyun.blend` | 블렌더에서 고칠 때 (5.x 필요) |

옷 벗기는 법, 표정 이름, 동작 목록, 물리 뼈, 유니티·언리얼 설정은 [export/README.txt](export/README.txt)에 있습니다.

## VRChat과 BOOTH (`booth/`)

VRChat용은 삼각형 62,307개로 줄인 별도 모델입니다. lilToon 머티리얼, 메뉴(후드티, 반바지, 표정 11개), 립싱크 15개, 시선, 눈 깜빡임, PhysBone을 유니티 에디터 스크립트가 자동으로 조립합니다. Quest는 지원하지 않습니다.

| 파일 | 내용 |
|---|---|
| `HanSeohyun_Setup.unitypackage` | VRChat SDK와 lilToon이 있는 유니티 프로젝트에 넣고 `HanSeohyun > 1. 아바타 만들기`를 누르는 조립용 패키지. 배포용 패키지는 `HanSeohyun > 2. 배포용 패키지 내보내기`로 만듦 |
| `올리는_순서.txt` | 유니티 확인부터 BOOTH 상품 등록까지의 순서 |
| `상품글.txt`, `사진/` | 상품명, 태그, 설명글(일본어·한국어·영어), 상품 사진과 이용 조건 요약표 |
| `VRChat/` | 받는 사람용 설명서와 의상 제작용 바디 (회색 타이즈를 입은 마네킹) |

사용자 컴퓨터의 코딩 에이전트에게 통째로 맡길 때는 `bash src/build.sh vrchat`이 만드는 `src/vrchat/out/HanSeohyun_Kit.zip`을 씁니다. 지시서(`src/vrchat/kit/AGENTS.md`), 클릭 없이 조립·검사·묶기까지 하는 `run.ps1`, 올릴 파일이 다 들어 있습니다.

조립 스크립트는 VRChat SDK 3.10.1과 lilToon 2.4.1에 맞춰 컴파일까지만 확인했고, 유니티에서 실행해 보지는 못했습니다.

## 뷰어로 보기

```bash
cd viewer && python -m http.server 8000
```

브라우저에서 `http://localhost:8000`을 엽니다. 파일을 더블클릭해서 열면 브라우저가 모델을 읽지 못합니다. 옷, 머리, 표정, 말하기(립싱크), 동작, 물리, 조명을 바꿔 볼 수 있고 카메라는 어느 방향으로든 돌아갑니다.

`표정 > 내 얼굴로 움직이기`를 켜면 웹캠에 비친 고개, 눈, 눈썹, 입을 캐릭터가 따라 합니다. 얼굴 인식(MediaPipe)은 브라우저 안에서 돌고 영상은 어디로도 보내지 않습니다. 인식 파일 약 9.5MB는 처음 켤 때 읽습니다. 브라우저는 `https` 주소나 `localhost`에서만 카메라를 허용합니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `export/` | 완성 모델, 텍스처, VRM용 동작, 사용 설명서, 이용약관 |
| `booth/` | VRChat용 유니티 패키지와 BOOTH 상품 자료 |
| `viewer/` | 웹 뷰어. `viewer/assets/`가 뷰어용 가벼운 모델 |
| `preview/` | 미리보기 이미지 |
| `src/model/` | 몸, 얼굴, 머리, 옷, 리깅, 동작을 만드는 소스와 그 재료 |
| `src/export/` | 완성 파일(FBX, GLB, blend, VRM)을 뽑는 소스 |
| `src/vrchat/` | VRChat용 모델, 유니티 조립 스크립트, PSD, BOOTH 자료를 만드는 소스 |
| `src/license/` | 이용 조건 요약표를 그리는 소스와 약관 번역. 조건을 바꾸면 `node src/license/table.cjs ko`(`ja`, `en`)로 다시 그림 |
| `src/lib/` | 같이 쓰는 도구 (렌더러, 텍스처 굽기, 묶기) |
| `src/data/`, `src/start/` | 원본 동작 데이터, 바탕 메시 |

## 고쳐서 다시 뽑기

Python 3.13에서 만들었습니다. 완성 파일까지 뽑으려면 Node.js와 Playwright, 그리고 `bpy` 5.3이 더 필요합니다.

```bash
pip install -r requirements.txt

bash src/build.sh model     # 모델과 뷰어 데이터. 4코어에서 2분쯤
bash src/build.sh export    # GLB, FBX, blend, VRM. 2분쯤
bash src/build.sh vrchat    # VRChat용 패키지, PSD, BOOTH 자료와 zip. export를 먼저 돌려야 함
bash src/build.sh           # model과 export
```

`bpy`를 다른 가상환경에 설치했다면 `PY=... BPY=...`로 파이썬 위치를 알려 줍니다.

- 이 순서는 `fig3.py`(몸매 조형 마지막 단계)부터 시작합니다. 그 앞 단계(바탕 메시 다듬기, 얼굴 조형, 머리카락, 후드 본)의 결과는 `src/model/`에 `.pkl`로 들어 있고, 만든 소스도 같이 있지만 처음부터 한 번에 돌아가게 묶여 있지는 않습니다.
- 컨셉 그림은 저장소에 없습니다. 없어도 다시 뽑을 수 있고, 후드와 속옷·반바지 텍스처를 다시 그릴 때만 필요합니다. [src/concept/README.txt](src/concept/README.txt)

## 소스 지도 (`src/model/`)

| 파일 | 맡은 것 |
|---|---|
| `fig1.py` ~ `fig5.py`, `cover.py` | 몸매. `fig3.py`가 비율과 흐름, `fig5.py`가 결과를 캐릭터에 넣음 |
| `bust2.py`, `bustw.py`, `axilla.py` | 가슴 모양, 흔들릴 때 같이 움직이는 범위, 겨드랑이에서 팔로 이어지는 살 |
| `relief.py` | 쇄골, 목 힘줄. 모양과 노말맵, 색이 같은 선을 씀 |
| `headA.py`, `headB.py`, `facetopo.py`, `facejoin.py`, `skin4.py` | 두상, 얼굴 토폴로지, 얼굴과 몸 잇기 |
| `eyes.py`, `facerig2.py`, `facemesh.py` | 눈·눈썹·입선, 표정과 입모양 |
| `hairA.py`, `hairD.py`, `hairmesh.py`, `drape.py` | 머리카락 가닥, 메시와 물리 체인, 몸과 옷 위에 늘어뜨리기 |
| `hoodA.py` ~ `hoodC.py`, `hoodfit.py`, `hoodmesh.py`, `cords.py` | 후드티와 끈 |
| `lower.py`, `innermesh.py` | 반바지, 면 브라와 팬티 |
| `rigpos.py`, `rig2.py`, `clothw.py`, `helpers.py` | 관절 위치, 웨이트, 보조 뼈 |
| `anims.py`, `retarget.py`, `solid.py`, `props.py` | 공개 동작을 이 골격에 옮기기, 팔이 몸을 뚫지 않게 하기, 휴대폰·마이크 |
| `colliders.py` | 머리카락과 끈이 부딪히는 몸 모양 |
| `uv_skin.py`, `uv_hoodie.py`, `tex_skin.py`, `tex_hoodie.py`, `tex_inner.py`, `tex_hair.py` | UV와 텍스처 (알베도, 노말, ORM) |
| `export2.py` | 뷰어용 모델로 묶기 |
| `ovl.py`, `twistcheck.py` | 검사: UV 겹침, 뼈 비틀림 |

소스 좌표는 cm이고 +X가 캐릭터의 왼쪽, +Y가 위, +Z가 앞입니다. 완성 파일은 m 단위입니다.

## 알려진 한계

- 유니티와 언리얼에서는 아직 직접 열어 보지 않았습니다. 확인한 것은 블렌더 5.3과 웹용 VRM 로더(three-vrm)입니다.
- FBX와 GLB를 기본 재질로 보면 뷰어보다 실사풍으로 보입니다. 툰 셰이더를 씌워야 뷰어 느낌이 납니다.
- 다른 곳에서 받은 동작을 FBX에 입히면 보조 뼈가 움직이지 않아 소매와 팔꿈치가 어색할 수 있습니다. 그럴 때는 VRM이 낫습니다.
- VRM은 물리가 뷰어보다 단순해서, 격한 춤에서는 옆머리가 어깨 위로 넘어가기도 합니다.
- 웹 뷰어는 옷 잔주름 노말맵의 위아래 방향이 뒤집혀 있습니다. 눈으로는 거의 구분되지 않고, 완성 파일은 맞게 되어 있습니다.

## 라이선스

![한서현 3D 모델 이용 조건 요약표](export/TERMS_summary.png)

- 완성 모델(`export/`)은 [이용약관](export/TERMS.txt)에 따라 쓸 수 있습니다. 상업적으로 써도 되고 크레딧은 적지 않아도 되지만, 모델 파일을 재배포하거나 판매할 수는 없습니다. VRM 파일 안의 허가 정보도 약관에 맞춰 두었습니다.
- 소스(`src/`)와 웹 뷰어의 사용 조건은 아직 정하지 않았습니다. 정하기 전까지는 허락 없이 쓰거나 재배포할 수 없습니다.
- 가져다 쓴 다른 사람의 자료는 [LICENSES.md](LICENSES.md)에 정리했습니다.
