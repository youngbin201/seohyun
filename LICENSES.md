# 가져다 쓴 자료

| 무엇 | 출처 | 라이선스 |
|---|---|---|
| 동작 21개 (`idle`, `concept`, `apose`, `tpose`를 뺀 나머지) | [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app) | 동작 데이터는 CC0 1.0 |
| 동작 `idle` | [ChatVRM](https://github.com/pixiv/ChatVRM)의 `idle_loop.vrma` | MIT (아래 전문) |
| 몸의 바탕 메시 | VRoid Studio 샘플 아바타 HairSample_Female | CC0 1.0 |
| `viewer/vendor/` | [three.js](https://github.com/mrdoob/three.js) | MIT ([전문](viewer/vendor/three-LICENSE.txt)) |
| `viewer/vendor/mediapipe/` | [MediaPipe](https://github.com/google-ai-edge/mediapipe) Tasks Vision 0.10.35와 Face Landmarker 모델 | Apache 2.0 ([전문](viewer/vendor/mediapipe/LICENSE.txt)) |
| `src/license/font/` | [Pretendard, Pretendard JP](https://github.com/orioncactus/pretendard) | SIL OFL 1.1 ([전문](src/license/font/OFL.txt), [JP](src/license/font/OFL_JP.txt)) |

동작은 이 캐릭터의 골격에 맞게 옮기고 다듬었습니다. 몸, 얼굴, 옷은 새로 조형하고 토폴로지를 다시 짰습니다. 텍스처, 머리카락, 의상과 `concept`·`apose`·`tpose` 포즈는 이 캐릭터용으로 새로 만들었습니다.

## ChatVRM

```
MIT License

Copyright (c) 2023 pixiv Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
