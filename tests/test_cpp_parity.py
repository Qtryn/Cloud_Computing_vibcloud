import os,shutil,subprocess
import numpy as np,pytest
from vibcloud.core import features,signal,FAULTS
@pytest.mark.skipif(not shutil.which('g++'),reason='g++ unavailable')
def test_cpp_parity(tmp_path):
    exe=tmp_path/('features.exe' if os.name=='nt' else 'features'); subprocess.run(['g++','-std=c++17','-O2','firmware/host/features_cli.cpp','-o',str(exe)],check=True)
    for f in ('normal',*FAULTS):
        x=signal(np.random.default_rng(12),f); out=subprocess.check_output([str(exe)],input=' '.join(str(float(v)) for v in x.ravel()),text=True); np.testing.assert_allclose(np.fromstring(out,sep='\n'),features(x),rtol=2e-5,atol=1e-7)
