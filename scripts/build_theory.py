"""Build all three versioned theory PDFs with local TeX; keep auxiliary files ignored."""

from datetime import datetime, timezone
from pathlib import Path
import os
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / 'references'
DOCUMENTS = (('euskara_manual.tex', 'EUSkaRA_manual'),
             ('euskara_manual_en.tex', 'EUSkaRA_manual_en'),
             ('main.tex', 'SP_system'))


def main() -> int:
    latexmk = shutil.which('latexmk')
    if latexmk is None:
        raise SystemExit('latexmk is required. Install TeX Live/MacTeX with pdfLaTeX and BibTeX.')
    env = dict(os.environ)
    # Stabilize dates for this source edition. A pinned TeX distribution is
    # still necessary when comparing output bytes across different machines.
    env['FORCE_SOURCE_DATE'] = '1'
    env['BIBINPUTS'] = str(REFERENCES) + os.pathsep + env.get('BIBINPUTS', '')
    for source, name in DOCUMENTS:
        edition = (2026, 10, 8) if source == 'main.tex' else (2026, 12, 22)
        env['SOURCE_DATE_EPOCH'] = str(int(datetime(*edition, tzinfo=timezone.utc).timestamp()))
        directory = ROOT / 'build' / 'theory' / name
        directory.mkdir(parents=True, exist_ok=True)
        print(f'Building references/{source}', flush=True)
        command = [latexmk, '-g', '-pdf', '-interaction=nonstopmode', '-halt-on-error',
                   '-file-line-error', '-no-shell-escape', '-outdir=' + str(directory),
                   '-jobname=' + name, source]
        result = subprocess.run(command, cwd=REFERENCES, env=env,
                                capture_output=True, text=True, errors='replace')
        (directory / 'build-output.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            print((result.stdout + result.stderr)[-6000:])
            return result.returncode
        log = (directory / (name + '.log')).read_text(errors='replace')
        unacceptable = ('There were undefined references', 'multiply defined',
                        'There were undefined citations', 'Overfull \\hbox', 'Overfull \\vbox')
        if any(message in log for message in unacceptable):
            print(f'Review unresolved references or layout in {directory / (name + ".log")}')
            return 1
        output = directory / (name + '.pdf')
        if not output.is_file():
            raise RuntimeError(f'TeX did not produce {output}')
        shutil.copyfile(output, REFERENCES / output.name)
        print(f'Wrote references/{output.name}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
