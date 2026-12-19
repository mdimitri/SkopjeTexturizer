from pathlib import Path
import cv2,numpy as np,json
d=Path(__file__).parent
read=lambda p:json.loads(p.read_bytes())
config=read(d/'settings.json')
n=config['address']
ids={n:config['id']}
faces={n:config['face']}
def layout(number):
 assert number==n
 return np.array(config['center']),config['angle'],np.array(config['ring'])
