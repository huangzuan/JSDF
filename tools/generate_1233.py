from generate_1249 import build
build('1233','33')
build('1233','34',red=False)
for suffix in ('35','41','38','37','43'):
    build('1233',suffix,red=suffix in ('41','37'))

from add_door_buttons import apply_buttons
apply_buttons(("kintetsu_1233_ve37_",))
