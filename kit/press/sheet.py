import sys
from PIL import Image
V=sys.argv[1]; R=[int(x) for x in sys.argv[2:]]
m=Image.new('RGB',(1500,533*len(R)))
for row,ri in enumerate(R):
    for i,f in enumerate((20,60,110,160,215)): m.paste(Image.open(f'p{V}_{ri}_{f}.png').resize((300,533)),(i*300,row*533))
m.save(f'sheet{V}.png')
