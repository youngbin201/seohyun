#!/bin/bash
# 사용법:  bash build.sh model    모델과 웹 뷰어 데이터 (viewer/assets)
#          bash build.sh export   완성 파일 (export/: GLB, FBX, blend, VRM, vrma, 텍스처)
#          bash build.sh          둘 다
# PY = requirements.txt 를 설치한 파이썬,  BPY = bpy 5.3 을 설치한 파이썬
set -u
cd "$(dirname "$0")/model" || exit 1
PY=${PY:-python3}; BPY=${BPY:-python3}; L=../out/log; mkdir -p $L ../out/{r,r9,b2,x1,fg} ../export/tex ../export/build/{anim,bake}
export BODY=b4.pkl
# 옷 텍스처 두 장은 컨셉 그림을 보고 그리므로, 그림이 없으면 저장소에 있는 것을 그대로 씀
art=1; [ -e ../concept/concept.png ] && [ -e ../concept/concept4.png ] || { art=0; echo "컨셉 그림이 없어서 후드와 속옷·반바지 텍스처는 다시 그리지 않고 지금 것을 그대로 씁니다"; }
fail=$L/FAILED; rm -f $fail
run() { local n=$1; shift; [ -e $fail ] && return; local t=$SECONDS; if "$@" > $L/$n.log 2>&1; then echo "  $n $((SECONDS - t))초"; else echo "  $n 실패 -> src/out/log/$n.log"; tail -n 5 $L/$n.log; touch $fail; fi; }
check() { [ -e $fail ] && exit 1; return 0; }

model() {
  echo "1. 몸"; for s in fig3 fig4 fig5; do run $s $PY $s.py; done; check
  echo "2. 피부, 속옷, 반바지"
  { run skin4 $PY skin4.py; run uv_skin $PY uv_skin.py; run skinmesh $PY skinmesh.py; } &
  for g in bra panty shorts; do run $g $PY lower.py $g & done; wait; check
  echo "3. 후드, 얼굴"; { run clothw $PY clothw.py; run hoodfit $PY hoodfit.py; } & run facemesh $PY facemesh.py & wait; check
  echo "4. 충돌체, 머리 늘어뜨리기"; { run colliders $PY colliders.py; run drape $PY drape.py; run extras2 $PY extras2.py; } & run innermesh $PY innermesh.py & run solid $PY solid.py & wait; check
  echo "5. 텍스처"; for s in tex_skin tex_inner tex_hoodie; do [ $s = tex_skin ] || [ $art = 1 ] || continue; run $s $PY $s.py & done; wait; check
  echo "6. 동작, 묶기"; run anims $PY anims.py; run export2 $PY export2.py; check
}

export_files() {
  local E=../export
  echo "7. 내보내기용 텍스처, 부품"; for w in skin inner hoodie; do [ $w = skin ] || [ $art = 1 ] || continue; run tex_big_$w $PY $E/tex.py $w & done; run parts $PY $E/parts.py & wait; check
  echo "8. 뷰어에서 자세와 머리 색 읽기"; run hairprep $PY $E/hairprep.py; run pose_rest node $E/page.cjs rest; check
  run pose_1 node $E/page.cjs anim idle,stand,phone,talk,sit,sittalk,walk,walkhappy &
  run pose_2 node $E/page.cjs anim run,hello,clap,cheer,thumb,puzzled,reject,salute,fist &
  run pose_3 node $E/page.cjs anim jump,sing,groove,charleston,pump,concept,apose,tpose & wait; check
  run hair_page node $E/page.cjs hair 4096; run hairtex $PY $E/hairtex.py; run fin $PY $E/fin.py; check
  echo "9. 파일 만들기"; run model $PY $E/model.py; run glb $PY $E/glb.py; check
  run vrm $PY $E/vrm.py & run blend $BPY $E/bl_build.py blend & run fbx $BPY $E/bl_build.py fbx & wait; rm -f ../../export/*.blend1; check
}

case "${1:-all}" in model) model;; export) export_files;; all) model; export_files;; *) sed -n 2,5p ../build.sh; exit 1;; esac
echo "끝 (${SECONDS}초)"
