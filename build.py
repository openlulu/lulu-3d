"""运行 python3 build.py，依赖 numpy、Node.js 和 Sculta 0.4.7。"""
import numpy as np,struct,json,subprocess,pathlib
parts=[]
def ball(n,x,y,z,a,b,c,col='ffda73',r=0,N=40):
 rgb=','.join('%.4f'%(i/255) for i in bytes.fromhex(col))
 parts.append(f'{n} = sphere(1,segs={N},rings={N//2}) | scale({a},{b},{c}) | rot(0,{r},0) | move({x},{y},{z}) | color({rgb}) | smooth()')
ball('head',0,0,2.23,1,.837,.91,N=96)
ball('body',0,.055,1.12,.68,.54,.91,N=72)
ball('shorts',0,.05,.61,.722,.575,.412,'df7848',N=80)
ball('band',0,.05,.807,.662,.527,.085,'cf693c',N=64)
ball('orange',0,0,3.242,.207,.192,.151,'ff9833',N=56)
ball('stem',.01,0,3.414,.018,.018,.057,'74823b',13)
ball('leaf',.078,0,3.447,.085,.036,.022,'92b647',-19)
for i,s in enumerate([-1,1]):
 def side(n,x,*a,**kw):ball(n+str(i),s*x,*a,**kw)
 side('ear',.788,.002,2.829,.145,.096,.206,r=s*41)
 side('earInner',.806,-.08,2.853,.08,.024,.125,'f7b553',s*41)
 side('white',.36,-.723,2.667,.121,.092,.115,'fff8ff')
 side('iris',.351,-.789,2.671,.1,.057,.1,'4a3651')
 side('pupil',.349,-.818,2.675,.082,.039,.086,'1a1425')
 side('glint',.35-.033*s,-.855,2.715,.022,.011,.023,'ffffff',N=20)
 side('light',.35+.035*s,-.854,2.65,.01,.007,.01,'ffeddf',N=16)
 side('leg',.365,.031,.297,.22,.225,.246)
 side('cuff',.363,.044,.419,.316,.408,.186,'df7848')
 side('foot',.373,-.054,.151,.245,.302,.151)
 side('arm',.676,0,1.188,.163,.179,.402,r=-s*17)
 side('palm',.772,-.025,.929,.155,.174,.165)
 side('thumb',.74,-.155,.974,.074,.088,.092)
 for j in range(3):side('digit'+str(j),.78,.081-.102*j,.825+.016*abs(j-1),.076,.063,.093,N=24)
parts.append('smile = tube(['+','.join('(%f,%f,%f)'%(x,-1.126-0.62*x*x,1.882+1.65*x*x) for x in np.linspace(-.122,.122,19))+'],r=0.015) | color(0.23,0.09,0.055) | smooth()')
src='\n'.join(parts)+'\n'
pathlib.Path('lulu.sculta').write_text(src)
subprocess.run(['npx','-y','sculta-3d@0.4.7','eval','--scene','--strict','--out','lulu.glb'],input=src,text=True,check=True)
p=pathlib.Path('lulu.glb');raw=p.read_bytes();end=20+struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:end]);b=bytearray(raw[end+8:])
def read(k):
 a=g['accessors'][k];v=g['bufferViews'][a['bufferView']]
 return np.frombuffer(b,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],count=a['count']*(3 if a['type']=='VEC3' else 1),offset=v.get('byteOffset',0)).reshape(-1,3)
for m in g['meshes']:
 q=m['primitives'][0];at=q['attributes'];a=g['accessors'][at['POSITION']];v=read(at['POSITION']);x,y,z=v.T
 mat=g['materials'][q['material']]['pbrMetallicRoughness']
 mat['roughnessFactor']=.23 if m['name'].startswith(('iris','pupil')) else .81
 if m['name'] not in ['head','shorts','body']:continue
 if m['name']=='head':
  x*=1-.105*(y-2.23)
  h=(x/.79)**2+((y-2.045)/.56)**2
  front=np.clip(z*3,0,1)
  z+=front*(.32*np.exp(-.72*h**2)+.036*np.exp(-h))
  t=(front/(1+np.exp(7*(h-1))))[:,None]
  colors=(1-t)+t*np.array([1,.445,.128])
 elif m['name']=='body':x*=1-.22*(y-1.12);z[:]=.055+(z-.055)*(1-.19*(y-1.12))
 else:x*=1+.32*(y-.61);z[:]=.05+(z-.05)*(1+.32*(y-.61))
 a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
 f=read(q['indices']);u,w,k=v[f].transpose(1,0,2);norm=np.zeros_like(v)
 for col in f.T:np.add.at(norm,col,np.cross(w-u,k-u))
 read(at['NORMAL'])[:]=norm/np.maximum(1e-12,np.linalg.norm(norm,axis=1)[:,None])
 if m['name']=='head':
  data=colors.astype('<f4').tobytes();offset=len(b);del x,y,z,v
  b=b+data
  at['COLOR_0']=len(g['accessors']);g['accessors'].append(dict(bufferView=len(g['bufferViews']),componentType=5126,count=len(colors),type='VEC3'))
  g['bufferViews'].append(dict(buffer=0,byteOffset=offset,byteLength=len(data),target=34962))
g['buffers'][0]['byteLength']=len(b)
j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(j)+len(b)+28,len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
