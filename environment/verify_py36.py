#!/usr/bin/env python3
"""Lightweight environment self-test; not CFD solver/field validation."""
import csv
import json
import sys
import tempfile
from pathlib import Path


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require(sys.version_info[:2] == (3, 6), 'Expected Python 3.6.x')
    require(sys.prefix != sys.base_prefix, 'Use the dedicated venv interpreter')
    import numpy as np
    import matplotlib
    require(np.__version__ == '1.19.5', 'Expected NumPy 1.19.5')
    require(matplotlib.__version__ == '3.3.4', 'Expected Matplotlib 3.3.4')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        a = np.array([[2., 1.], [1., 2.]])
        require(np.allclose(np.linalg.eigvalsh(a), [1., 3.]),
                'NumPy eigensolver failed')
        binary = root / 'array.bin'
        a.astype('<f8').tofile(str(binary))
        read = np.memmap(str(binary), mode='r', dtype='<f8', shape=(2, 2))
        require(np.array_equal(read, a), 'Binary array read failed')
        del read
        csvfile = root / 'sample.csv'
        with csvfile.open('w', newline='') as out:
            writer = csv.writer(out)
            writer.writerow(['x', 'y'])
            writer.writerow([1, 2])
        with csvfile.open(newline='') as inp:
            require(list(csv.DictReader(inp)) == [{'x': '1', 'y': '2'}],
                    'CSV read failed')
        js = root / 'sample.json'
        js.write_text(json.dumps({'status': 'ok'}))
        require(json.loads(js.read_text())['status'] == 'ok', 'JSON read failed')
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        png = root / 'plot.png'
        fig.savefig(str(png))
        plt.close(fig)
        require(png.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'),
                'Agg PNG write failed')

    print('Python:', sys.version)
    print('Interpreter:', sys.executable)
    print('NumPy:', np.__version__)
    print('Matplotlib:', matplotlib.__version__)
    print('PASS: venv, numeric array, CSV, JSON, binary memmap and Agg plot')


if __name__ == '__main__':
    main()
