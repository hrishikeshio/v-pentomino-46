"""Check the physical residual refutation for the single surviving 2235-2011 corner triple."""
import argparse
import hashlib
import lzma
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORMULA_SHA256 = 'dbf00df666590a1012cb19a158302108a944154ea643ad57bc4e21c87c942783'


def check(work):
    with TemporaryDirectory(dir=work, prefix='side46-example-') as name:
        folder = Path(name)
        for suffix in ('cnf','lrat'):
            with lzma.open(HERE/f'2235-2011.{suffix}.xz','rb') as source, (folder/f'case.{suffix}').open('wb') as dest:
                shutil.copyfileobj(source,dest)
        with (folder/'case.cnf').open('rb') as file:
            assert hashlib.file_digest(file,'sha256').hexdigest() == FORMULA_SHA256
        checker = HERE.parents[1]/'square33-audit/VCheckRup.cs'
        def quoted(path):return "'"+str(path).replace("'","''")+"'"
        command = ('Add-Type -Path '+quoted(checker)+'\n[VCheckRup]::Run('
                   +quoted(folder/'case.cnf')+','+quoted(folder/'case.lrat')+')')
        subprocess.run(['pwsh','-NoProfile','-Command',command],check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,help='parent of the temporary verification folder')
    args = parser.parse_args(); check(args.work)
