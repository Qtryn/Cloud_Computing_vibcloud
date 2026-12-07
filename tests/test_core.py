import numpy as np,pytest
from vibcloud.core import *
from vibcloud.contracts import make,validate,encode
from vibcloud.simulator import messages
from ml.promote import check

def test_fft():
    t=np.arange(N)/FS; x=np.tile(np.sin(2*np.pi*20*t)[:,None],(1,3)); f=features(x); assert f.shape==(33,); assert f[0]==pytest.approx(2**-.5,rel=1e-5); assert np.argmax(f[3:11])==1; assert sum(f[3:11])==pytest.approx(.5,rel=.01)
def test_dc():
    assert np.allclose(features(np.ones((500,3))),0)
@pytest.mark.parametrize('fault',('normal',*FAULTS))
def test_synthetic(fault):
    x=signal(np.random.default_rng(1),fault); assert x.shape==(500,3); assert np.isfinite(features(x)).all()
def test_detector():
    d=Detector(1); assert [d.update(s) for s in [2,2,0,2,2,2,2,0]]==[False,False,False,False,False,True,True,False]
def test_contract():
    x=signal(np.random.default_rng(1)); d=make('dev','event',features(x),1,'v1',x); assert validate(d)==d; assert len(encode(d))>0; d['raw']=[]
    with pytest.raises(ValueError):validate(d)
def test_heartbeat():
    x=np.zeros((500,3)); d=make('dev','heartbeat',features(x),0,'v1');d['features'][0]=float('nan')
    with pytest.raises(ValueError):validate(d)
def test_raw_sim():
    d=next(messages('demo',1,0,mode='raw'));assert d['kind']=='raw';assert len(d['raw'])==500

def test_promotion():
    base={'version':'v1','dataset_sha256':'a','qualification_window_metrics':{'f1':.8,'precision':.8,'recall':.8}}
    with pytest.raises(ValueError):check(base,base)
    new={**base,'version':'v2','qualification_window_metrics':{'f1':.9,'precision':.9,'recall':.9}}; check(new,base)
    with pytest.raises(ValueError):check({**new,'dataset_sha256':'b'},base)
def test_heartbeat_during_anomaly():
    from vibcloud.simulator import window_messages
    batches=window_messages('demo',7,0,period=3,forced='imbalance'); assert any(d['kind']=='heartbeat' for d in next(batches)); next(batches); assert any(d['kind']=='heartbeat' for d in next(batches))
