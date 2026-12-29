"""bone list of the character (names as before) - parents only; positions live in rigpos.py"""
SKEL=dict(hips=(None,),spine=('hips',),chest=('spine',),upperChest=('chest',),neck=('upperChest',),head=('neck',))
for S in 'LR':
    SKEL.update({'shoulder'+S:('upperChest',),'upperArm'+S:('shoulder'+S,),'upperArmTwist'+S:('upperArm'+S,),'lowerArm'+S:('upperArm'+S,),'lowerArmTwist'+S:('lowerArm'+S,),'hand'+S:('lowerArm'+S,),
      'thigh'+S:('hips',),'thighTwist'+S:('thigh'+S,),'calf'+S:('thigh'+S,),'calfTwist'+S:('calf'+S,),'foot'+S:('calf'+S,),'toes'+S:('foot'+S,),'breast'+S:('upperChest',)})
    for f in ('thumb','index','middle','ring','pinky'):
        for j in (1,2,3): SKEL[f'{f}{j}{S}']=((f'hand{S}' if j==1 else f'{f}{j-1}{S}'),)
BONES=list(SKEL)
to_body=lambda P:P
