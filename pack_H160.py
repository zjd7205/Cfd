import gzip, hashlib, shutil, tempfile, tarfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir='.') as tmp:
    root=Path(tmp)/'compressible-FSI'
    root.mkdir()
    shutil.copyfile(__file__,str(root/'pack_H160.py'))
    (root/'README.md').write_text('# compressible-FSI\n\nH160 snapshots at step 800000, t=5. Each case preserves selected source and input paths, compressed diagnostic histories and final z0 partitions. No restart fields. Source reflects disk at collection time.\n')
    (root/'publish.sh').write_text("""#!/bin/bash
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
test "$(gh api user --jq .login)" = zjd7205
test ! -e .git
git init
git add -f README.md pack_H160.py SHA256SUMS publish.sh H160_*_cal_5s
git commit -m 'Archive H160 CL CMC CT at t=5'
git branch -M main
gh repo create zjd7205/compressible-FSI --private --source=. --remote=origin --push
test "$(git rev-parse HEAD)" = "$(git ls-remote origin refs/heads/main | cut -f1)"
echo 'Verified main'
""")
    for tag in ('CL','CMC','CT'):
        d=Path('H160_'+tag+'_cal_5s')
        if not d.is_dir(): raise SystemExit('Missing '+str(d))
        ranks=set()
        geom=src=0
        for p in d.rglob('*'):
            if any(s.startswith('.') for s in p.parts) or p.is_symlink() or not p.is_file(): continue
            n=p.name.lower()
            out=root/p
            hist=n.endswith('.csv') and n.startswith(('geometry_v06','history_v05','timing','interface_800000'))
            if n.startswith('z0_800000_rank') and n.endswith('.csv'):
                ranks.add(int(p.stem.split('rank')[-1]))
            elif hist: pass
            elif p.suffix.lower() in '.f .f90 .f95 .for .inc .h .c .cpp .mk .in .nml .sh .slurm .sbatch .py'.split() or n.startswith(('makefile','wall_para','license','copyright')):
                src+=int(n.endswith('.f90'))
            else: continue
            out.parent.mkdir(parents=True,exist_ok=True)
            if hist:
                if n=='geometry_v06.csv':
                    with p.open('rb') as f:
                        f.seek(max(0,p.stat().st_size-4096))
                        row=f.read().strip().splitlines()[-1].split(b',')
                        if int(row[0])!=800000 or not abs(float(row[1])-5)<1e-7: raise SystemExit(str(p))
                    geom+=1
                out=Path(str(out)+'.gz')
                with p.open('rb') as a,gzip.open(str(out),'wb',compresslevel=3) as b: shutil.copyfileobj(a,b)
            else: shutil.copyfile(str(p),str(out))
            if out.stat().st_size>=95*1024**2: raise SystemExit('Oversize '+str(out))
        print(tag,src,'F90',geom,'geometry',len(ranks),'ranks')
        if not src or not geom or ranks!=set(range(80)) or not (root/d/'opencfd2.in').exists(): raise SystemExit('Incomplete '+str(d))
    files=sorted(root.rglob('*'))
    with (root/'SHA256SUMS').open('w') as f:
        for p in files:
            if p.is_file(): f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n')
    with tarfile.open('H160_T5.tar.gz','x:gz',compresslevel=1) as t: t.add(str(root),arcname=root.name)
    print('Saved H160_T5.tar.gz')
