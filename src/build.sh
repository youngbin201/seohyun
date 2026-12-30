#!/bin/bash
# 사용법:  bash build.sh model    모델과 웹 뷰어 데이터 (viewer/assets)
#          bash build.sh export   완성 파일 (export/: GLB, FBX, blend, VRM, vrma, 텍스처)
#          bash build.sh vrchat   VRChat용 패키지, 의상 제작용 바디, PSD, BOOTH 자료 (booth/, src/vrchat/out/)
#          bash build.sh          model 과 export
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

vrchat() {
  local V=../vrchat O=../vrchat/out; mkdir -p $O $V/build/pic $V/build/ref
  echo "10. VRChat용 모델"; run vrc_pose $PY ../export/vrm.py vrchat; run vrc_model $PY $V/model.py; run vrc_folds $PY $V/folds.py; run vrc_config $PY $V/config.py; run vrc_fitting $PY $V/fitting.py; check
  run vrc_look $PY $V/look.py tpose,stand,phone,cheer,sit,salute,walk,hello,fist,apose,walkhappy,thumb,clap & run vrc_fbx $BPY $V/bl.py $V/build/vrc.pkl $O/HanSeohyun.fbx &
  run vrc_fit_fbx $BPY $V/bl.py $V/build/fitting.pkl $O/HanSeohyun_FittingBody.fbx & run vrc_fit_blend $BPY $V/bl.py $V/build/fitting.pkl $O/HanSeohyun_FittingBody.blend &
  for n in Hoodie Clothes Face Body Hair Parts; do run psd_$n $PY $V/psd.py $O/psd $n & done; wait; rm -f $O/*.blend1; check
  echo "11. 사진, 약관 요약표, 묶기"; $PY $V/booth/shots.py $V/build; for n in hero:1600x1600 turn:800x1500 face:700x700 pose:1000x1500; do run shot_${n%:*} node $V/look.cjs $V/build/pic/ ${n#*:} $V/build/${n%:*}.json & done
  for n in ref1:1000x1000 ref2:800x800; do run shot_${n%:*} node $V/look.cjs $V/build/ref/ ${n#*:} $V/build/${n%:*}.json & done
  for l in ko ja en; do run terms_$l node ../license/table.cjs $l & done; wait; check
  run booth_page node $V/booth/page.cjs $V/build/pic $V/build/page; run vrc_pack $PY $V/pack.py; run booth_pack $PY $V/booth/pack.py $V/build/page $O/psd $O/zip; run kit $PY $V/kit/kit.py ../../booth/사진 $O/zip $V/build/ref $O/HanSeohyun_Kit.zip; check
}

case "${1:-all}" in model) model;; export) export_files;; vrchat) vrchat;; all) model; export_files;; *) sed -n 2,6p ../build.sh; exit 1;; esac
echo "끝 (${SECONDS}초)"
