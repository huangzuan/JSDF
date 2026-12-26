from preview_1252 import render,root,Image,np
a=root/'train-pack/assets/kintetsu1233'
render(50,7,6.5,[0,22,0],'VC43.png','cab_a_vc43',a,np.array(Image.open(a/'textures/cab_a_vc43.png')),a.parent/'kintetsu1252')
