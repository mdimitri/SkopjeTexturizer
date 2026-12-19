from common import *
import torch
torch.set_num_threads(1)
print(torch.cuda.get_device_name(),vp.facade_regions.checkpoint())
vp.run(sorted(vs,key=lambda v:-v["pixels"]),parts,6,report)