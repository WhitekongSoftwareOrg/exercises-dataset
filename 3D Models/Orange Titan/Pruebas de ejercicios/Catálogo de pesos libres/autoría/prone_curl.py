"""Repose both feet relative to the tibias and carry one dumbbell between the arches."""
import bpy
from mathutils import Matrix,Vector
from math import atan2,radians
s=bpy.context.scene
rig=s.objects['ARM_Titan']
load=s.objects['pesa.R']
def correct():
    ankles=[]
    for side in 'LR':
        tibia=rig.pose.bones['Pierna.'+side]
        ankles.append(tibia.tail.copy())
    shaft=rig.pose.bones['Pierna.L'].vector
    pitch=atan2(shaft.z,shaft.y)+radians(118)
    frame=Matrix.Rotation(pitch,3,'X')
    for side,sign,ankle in zip('LR',(1,-1),ankles):
        foot=rig.pose.bones['Pie.'+side]
        rot=frame@Matrix.Rotation(radians(-sign*7.9),3,'Z')
        mat=(rot@foot.bone.matrix_local.to_3x3()).to_4x4()
        mat.translation=ankle
        foot.matrix=mat
        rig.pose.bones['DedosPie.'+side].matrix_basis=Matrix.Identity(4)
    center=(ankles[0]+ankles[1])*.5+frame@Vector((0,-.116,-.094))
    rot=frame@Matrix.Rotation(radians(-90),3,'Y')
    load.matrix_world=Matrix.LocRotScale(center,rot.to_quaternion(),Vector((.96,.82,.82)))
    bpy.context.view_layer.update()
