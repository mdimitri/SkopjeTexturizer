exec(open("work/volumes/showbench.py").read().split("for i in range(2):")[0])
def show(keys,titles,stem):
 for i in range(1,11):
    f=root/('%02d'%i)
    for k in keys:
        src=f/'tuning'/(k+'.png')
        a=cv2.imread(str(src),0)
        assert a is not None
        cv2.imwrite(str(f/(k+'-plot.png')),a)
 s=open("work/volumes/showbench.py").read()
 s=s[s.index("def board("):s.index("for i in range(2):")]
 s=s.replace("['input','native','cmp','marco','grounded']",str(['input']+[k+'-plot' for k in keys]))
 s=s.replace('SAM prompts target openings and balconies','Xpitfire   /   fixed camera and support').replace('mapping[j]','xpit').replace('m.thumbnail((w-10,h-4),Image.Resampling.LANCZOS)','m.thumbnail((w-10,h-4),Image.Resampling.LANCZOS)')
 env=dict(globals(),cols=['Photo']+titles)
 exec(s,env)
 for j in (0,1):
    env['board'](j*5,j*5+5).save(root/(stem+'-'+str(j+1)+'.jpg'),quality=96,subsampling=0)
show(['tile512','tile768','close','flip'],['512 tiled','768 tiled','512 smaller tiles','512 tiled + flip'],'settings')
show(['full512','full768','wide','mix'],['512 full','768 full','512 wider overlap','Multiscale + flip'],'more')
