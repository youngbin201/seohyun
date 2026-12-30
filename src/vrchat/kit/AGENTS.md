# 할 일: 한서현 아바타를 유니티에서 조립하고 BOOTH에 올릴 준비까지 끝내기

이 폴더에는 VRChat용 3D 아바타 "한서현"을 무료로 배포하는 데 필요한 것이 전부 들어 있다. 모델, 텍스처, 설명글, 사진, 약관은 완성되어 있고, **유니티에서 조립해 배포용 패키지를 만드는 일**과 **BOOTH 상품 등록**이 남았다.

사용자는 유니티나 명령어를 다룰 줄 모른다고 보고, 직접 할 수 있는 일은 묻지 말고 끝까지 한다. 답은 한국어로 짧게 한다. 사용자가 꼭 해야 하는 일은 아래 "사용자만 할 수 있는 일" 네 가지뿐이다.

끝났다고 할 수 있는 조건:

1. `run.ps1`의 `project`부터 `pack`까지 모든 단계가 `DONE`으로 끝났다.
2. `check`와 `verify` 사진을 직접 열어서 `reference`와 비교했다.
3. `upload/`에 zip 세 개(`HanSeohyun_VRChat.zip`, `HanSeohyun_Model.zip`, `HanSeohyun_Terms.zip`)가 있다.
4. BOOTH에 비공개로 저장된 상품이 있거나, 로그인이 안 되어 남은 일을 사용자에게 정확히 알려 줬다.

## 폴더

| 이름 | 내용 |
|---|---|
| `run.ps1` | 조립부터 압축까지 하는 스크립트. 단계별로 다시 돌려도 됨 |
| `HanSeohyun_Setup.unitypackage` | 모델, 텍스처, 조립용 에디터 스크립트. **조립 도구라서 BOOTH에는 올리지 않음** |
| `unity/HanSeohyunCheck.cs` | 만들어진 아바타를 검사하고 사진을 찍는 에디터 스크립트 |
| `reference/` | 같은 카메라로 미리 찍어 둔 정답 사진 8장 |
| `vrchat_zip/` | `HanSeohyun_VRChat.zip`에 들어갈 나머지 파일. `pack` 단계가 배포용 패키지를 더해서 묶음 |
| `upload/` | BOOTH에 올릴 zip. `Model`과 `Terms`는 이미 완성 |
| `booth/` | `product.json`(상품명, 카테고리, 태그, 가격, 설명글)과 `pictures/`(번호 순서대로 8장) |

## 1. 준비

Windows PowerShell에서 이 폴더를 기준으로 돌린다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File run.ps1 -Step doctor
```

`NEED`가 있으면 `-Step install`을 돌린다. 설치하는 것은 이것뿐이다: .NET SDK 8, VRChat 공식 명령어 도구 `vpm`, Unity Hub, Unity 2022.3.22f1(안드로이드 모듈 포함, 10GB 안팎). 시작하기 전에 무엇을 설치하는지 사용자에게 한 줄로 알린다. 이미 있는 유니티나 다른 프로젝트는 건드리지 않는다.

- 유니티 설치와 첫 실행은 10분을 훌쩍 넘길 수 있다. **백그라운드로 돌리고** `C:\HanSeohyunWork\status.txt`와 `C:\HanSeohyunWork\logs`를 보면서 기다린다. 도중에 끊지 않는다.
- 관리자 권한을 묻는 창(UAC)이 뜨면 사용자가 눌러야 한다. 미리 알려 준다.
- 작업 폴더는 `C:\HanSeohyunWork`다. 바꾸려면 `-Work`로 한글과 공백이 없는 짧은 경로를 준다. 이 폴더(키트)의 경로에는 한글이 있어도 되지만, `-importPackage`가 실패하면 `HanSeohyun_Setup.unitypackage`를 작업 폴더로 복사해서 시도한다.
- `vpm new`가 안 되면 `vpm install templates`를 다시 돌린다. 그래도 안 되면 VRChat이 공개한 템플릿 저장소 `https://github.com/vrchat-community/template-avatar`를 받아 `C:\HanSeohyunWork\HanSeohyun`에 풀고 `vpm resolve project`를 돌린다.
- macOS는 `dotnet tool install --global vrchat.vpm.cli`, Unity Hub로 2022.3.22f1 설치, `pwsh run.ps1`로 같은 단계를 돌린다.

## 2. 조립, 검사, 묶기

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File run.ps1 -Step all
```

순서는 `project`(프로젝트 만들고 VRChat SDK와 lilToon 넣기), `import`(모델과 조립 스크립트 넣기), `build`(조립), `check`(검사와 사진), `export`(배포용 패키지), `verify`(새 프로젝트에 배포용 패키지를 넣어서 받는 사람 처지로 다시 검사), `pack`(zip)이다. 실패하면 원인을 고치고 **그 단계부터** 다시 돌린다.

`check`와 `verify`가 끝나면 `C:\HanSeohyunWork\check`와 `verify`의 사진 8장을 **직접 열어서** `reference`의 같은 이름과 비교한다.

- 같아야 하는 것: 얼굴 생김새, 눈동자와 속눈썹, 머리 모양, 옷 모양과 색, 크기와 위치, 표정이 바뀌는 것
- 달라도 되는 것: 그림자 경계, 외곽선 굵기, 전체 밝기의 작은 차이 (`reference`는 lilToon이 아닌 셰이더로 찍었음)
- 고쳐야 하는 것: 분홍색, 텍스처가 빠져서 하얗거나 회색, 얼굴 선이 검은 판으로 보임, 눈이 비거나 뒤집힘, 메시가 찢어지거나 흩어짐, 옷 밖으로 피부가 뚫고 나옴, 굵은 검은 외곽선

## 3. 오류가 났을 때

조립 스크립트는 VRChat SDK 3.10.1과 lilToon 2.4.1에 맞춰 컴파일까지만 확인했고 **실제 유니티에서는 한 번도 돌려 보지 못했다.** 처음 돌릴 때 고칠 것이 나올 수 있다.

- `C:\HanSeohyunWork\HanSeohyun\Assets\HanSeohyun\Editor\HanSeohyunSetup.cs`를 직접 고치고 `-Step build`, `check`, `export`, `verify`, `pack`을 차례로 돌린다. **`import`와 `all`은 고친 스크립트를 원래대로 덮어쓰니** 고친 뒤에는 쓰지 않는다. 조립에 쓰는 숫자는 옆의 `setup.json`에 있다.
- 검사 스크립트를 고쳤으면 `unity/HanSeohyunCheck.cs`에도 똑같이 반영한다. 검사를 통과시키려고 기준을 낮추지 않는다. 검사 자체가 틀렸다는 근거가 있을 때만 고치고, 무엇을 왜 고쳤는지 보고한다.
- 유니티가 빨간 줄을 내도 종료 코드가 0일 수 있다. `logs`에서 `error`와 `Exception`을 한 번씩 찾아본다. VRChat SDK가 로그인이나 네트워크 때문에 내는 줄은 넘어간다.

바꾸지 않는 것:

- 얼굴, 몸매, 머리, 옷의 모양과 텍스처 색. 이상해 보이면 고치지 말고 사용자에게 사진과 함께 알린다.
- 삼각형 62,307개. 7만 개를 넘기지 않는다.
- 후드티나 반바지를 끄면 면 속옷이 자동으로 켜지는 구조. 속옷을 끄는 메뉴나 속옷 없는 몸은 만들지 않는다.
- 이용약관의 허가 여부와 `upload/HanSeohyun_Model.zip`의 내용.

## 4. BOOTH 상품 등록

브라우저를 다룰 수 있으면 `https://manage.booth.pm`에서 사용자의 BOOTH 계정으로 직접 등록한다. 로그인은 사용자가 한다. 브라우저를 다룰 수 없으면 `booth/` 폴더를 열어 주고 어디에 무엇을 붙여 넣는지 순서대로 알려 준다.

1. 새 상품 > 다운로드 상품
2. 상품명, 카테고리, 태그, 가격(0엔), 연령(전 연령), 설명글을 `booth/product.json`에서 그대로 옮긴다. 새로 지어내거나 줄이지 않는다. 글자 수 제한 등으로 줄여야 하면 무엇을 줄였는지 알린다.
3. `booth/pictures/`의 사진을 번호 순서대로 올린다.
4. `upload/`의 zip 세 개를 올린다. `HanSeohyun_Setup.unitypackage`는 올리지 않는다.
5. **비공개(下書き・非公開)로 저장**하고 미리 보기에서 줄바꿈, 사진 순서, 파일 세 개, 가격 0엔을 확인한다.
6. 사용자에게 미리 보기를 보여 주고 공개해도 되는지 묻는다. 공개하겠다고 하면 그때 공개한다. 샵 자체가 비공개 상태일 수 있으니, 그 경우 샵 공개도 같이 해야 남에게 보인다고 알려 준다.

화면의 이름이나 순서가 다르면 화면에 맞춘다. 유료 옵션, 광고, 다른 상품, 계정과 정산 정보는 건드리지 않는다.

## 사용자만 할 수 있는 일

비밀번호를 묻거나 대신 입력하지 않는다. 필요할 때 하나씩, 무엇을 누르면 되는지 짧게 부탁한다.

1. **유니티 무료 라이선스**: Unity Hub를 열고 로그인 > 설정 > Licenses > Add > Get a free personal license. `run.ps1`이 `NEED_USER`라고 알려 준다.
2. **BOOTH 로그인과 마지막 공개 결정**
3. **VRChat 안에서 확인(권장)**: 유니티로 `C:\HanSeohyunWork\HanSeohyun`을 열고 `Assets/HanSeohyun_Scene`을 연 다음 VRChat SDK > Show Control Panel에서 로그인하고, Builder 탭에서 Private으로 업로드한다. 입 움직임, 눈 깜빡임, 메뉴의 Hoodie·Shorts·Face, 앉았을 때 밑단, 머리 흔들림을 본다. 이상하면 고치고 `export`부터 다시 돌린다. VRChat 계정 등급이 낮으면 업로드가 안 될 수 있다. 건너뛰면 "VRChat 안에서는 확인하지 않음"이라고 보고한다.
4. **관리자 권한 창 승인**

## 보고

끝나면 이것만 알려 준다: 어디까지 됐는지, 고친 것이 있으면 무엇을 왜 고쳤는지, 확인하지 못한 것, 사용자가 할 일. 검사 결과를 실제보다 좋게 말하지 않는다.
