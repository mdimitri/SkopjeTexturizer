"""Batched screening on the rectified plane. Full projection is checked in WebGL."""
import torch
import torch.nn.functional as F


def screen(images,target,valid):
    # Signed edges at the same place; use tolerant overlap for a slight offset.
    # No gradients against hidden pixels or the crop border.
    batch=torch.cat((target[None],images),0)
    cost=(images-target).abs().clamp_max(80)
    for axis in (1,2):
        before,after=batch.roll(1,axis),batch.roll(-1,axis)
        keep=valid&valid.roll(1,axis-1)&valid.roll(-1,axis-1)
        if axis==1:
            keep[[0,-1]]=False
        else:
            keep[:,[0,-1]]=False
        diff=(before-after).clamp(-64,64)*keep
        response=diff.abs()
        near=F.max_pool2d(response,3,1,1)
        # Bidirectional. Extra lines as well as missing lines count.
        deficit=(response[:1]-near[1:]).relu()+(response[1:]-near[:1]).relu()
        cost=.5*cost if axis==1 else cost
        cost=cost+.42*deficit+.16*(diff[1:]-diff[:1]).abs()
    return cost
