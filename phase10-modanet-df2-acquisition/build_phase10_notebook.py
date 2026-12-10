import json
from pathlib import Path
cells=[]
def md(s): cells.append({"cell_type":"markdown","metadata":{},"source":s.splitlines(True)})
def code(s): cells.append({"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":s.splitlines(True)})
md("""# Wardrobe AI — Phase 10: Dataset Acquisition & Profiling

Resumes the existing research pipeline: checks Drive, acquires ModaNet annotations, detects Fashionpedia/DeepFashion2 annotations, configures existing Phase 5 read-only extractors, runs tests and produces reports.

**Not a training notebook.** DeepFashion2 requires its official password-gated download. ModaNet/DeepFashion2 are research/non-commercial only. Annotation licences do not automatically grant rights to underlying images.
""")
code("""from google.colab import drive
drive.mount('/content/drive')
from pathlib import Path
import json, shutil, subprocess, sys, zipfile
ROOT=Path('/content/drive/MyDrive/wardrobe-os')
RESEARCH=ROOT/'research'
ANNOTATIONS=ROOT/'01_original_annotations'
DATASETS=ROOT/'00_original_datasets'
REPORTS=ROOT/'06_reports_logs'
for p in (ROOT,RESEARCH,ANNOTATIONS,DATASETS,REPORTS): p.mkdir(parents=True,exist_ok=True)
print('Workspace:',ROOT)
""")
md("""## 1. Import research package if needed

If the research scripts are already in Drive, this skips upload. Otherwise upload wardrobe-os-research-upload.zip from the local research/phase6-acquisition-prep folder.
""")
code("""required=[RESEARCH/'phase3-taxonomy-spec'/'canonical_categories.json',RESEARCH/'phase5-count-extraction'/'scripts'/'run_all.py']
if all(p.exists() for p in required):
    print('Research package already present; preserving it.')
else:
    from google.colab import files
    uploaded=files.upload()
    zips=[n for n in uploaded if n.lower().endswith('.zip')]
    if not zips: raise RuntimeError('Upload wardrobe-os-research-upload.zip')
    with zipfile.ZipFile(zips[0]) as z:
        bad=[n for n in z.namelist() if n.startswith('/') or '..' in Path(n).parts]
        if bad: raise RuntimeError(f'Unsafe ZIP paths: {bad[:5]}')
        z.extractall(ROOT)
    print('Research package extracted.')
""")
code("""fashion_train=ANNOTATIONS/'fashionpedia'/'instances_attributes_train2020.json'
fashion_val=ANNOTATIONS/'fashionpedia'/'instances_attributes_val2020.json'
df2_candidates=[ANNOTATIONS/'deepfashion2'/'train_annos',ANNOTATIONS/'deepfashion2'/'train'/'annos']
print('Fashionpedia train:',fashion_train.exists(),fashion_train)
print('Fashionpedia val:',fashion_val.exists(),fashion_val)
print('DeepFashion2 candidates:',[str(p) for p in df2_candidates if p.exists()])
""")
md("""## 2. Acquire ModaNet annotations

Clones the official eBay ModaNet repository and copies its training annotation JSON only. It does not download PaperDoll images.
""")
code("""DATASETS.mkdir(parents=True,exist_ok=True)
repo=DATASETS/'modanet-repo'
modanet_dir=ANNOTATIONS/'modanet'
modanet_dir.mkdir(parents=True,exist_ok=True)
if not repo.exists(): subprocess.run(['git','clone','--depth','1','https://github.com/eBay/modanet',str(repo)],check=True)
found=list(repo.rglob('modanet2018_instances_train.json'))
target=modanet_dir/'modanet2018_instances_train.json'
if found and not target.exists(): shutil.copy2(found[0],target)
print('ModaNet annotation:',target if target.exists() else 'NOT FOUND')
""")
md("""## 3. DeepFashion2 manual download checkpoint

Use the official access process described in research/phase6-acquisition-prep/download_instructions.md. Extract official training annotation JSON files to:

MyDrive/wardrobe-os/01_original_annotations/deepfashion2/train_annos/

Do not paste passwords into notebook code.
""")
code("""df2_annos=next((p for p in df2_candidates if p.exists()),None)
print('DeepFashion2 JSON count:',len(list(df2_annos.glob('*.json'))) if df2_annos else 0)
""")
md("""## 4. Configure existing Phase 5 extractors

Only detected real source files are configured. Existing source annotations are not modified.
""")
code("""PHASE5=RESEARCH/'phase5-count-extraction'
CONFIG=PHASE5/'config'
CONFIG.mkdir(parents=True,exist_ok=True)
paths={}
if fashion_train.exists(): paths.setdefault('fashionpedia',{})['train_json']=str(fashion_train)
if fashion_val.exists(): paths.setdefault('fashionpedia',{})['val_json']=str(fashion_val)
modanet_json=modanet_dir/'modanet2018_instances_train.json'
if modanet_json.exists(): paths['modanet']={'instances_json':str(modanet_json)}
df2_annos=next((p for p in df2_candidates if p.exists()),None)
if df2_annos and any(df2_annos.glob('*.json')): paths['deepfashion2']={'annos_dir':str(df2_annos)}
if not paths: raise RuntimeError('No supported annotation inputs found; add real annotation files first.')
config_path=CONFIG/'paths.json'
config_path.write_text(json.dumps(paths,indent=2),encoding='utf-8')
print(json.dumps(paths,indent=2))
""")
md("""## 5. Run Phase 5 fixture self-tests and extraction
""")
code("""scripts=PHASE5/'scripts'
subprocess.run([sys.executable,'-I',str(scripts/'selftest_fixtures.py')],cwd=PHASE5,check=True)
subprocess.run([sys.executable,'-I',str(scripts/'run_all.py')],cwd=PHASE5,check=True)
print('Extraction run finished.')
""")
md("""## 6. Review outputs and record provenance
""")
code("""OUT=PHASE5/'outputs'
for name in ['public_counts_by_canonical_class.csv','public_counts_by_original_category.csv','public_counts_by_mapping_confidence.csv','dataset_image_statistics.csv','count_extraction_issues.md']:
    p=OUT/name
    print(('FOUND ' if p.exists() else 'MISSING ')+str(p))
    if p.exists(): print(p.read_text(encoding='utf-8')[:10000])
manifest={'workspace':str(ROOT),'configured_sources':paths,'outputs':{p.name:p.stat().st_size for p in OUT.iterdir() if p.is_file()} if OUT.exists() else {},'note':'Counts reflect annotations actually present; no missing source is imputed.'}
manifest_path=REPORTS/'phase10_colab_run_manifest.json'
manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Manifest saved:',manifest_path)
""")
md("""## Stop — do not train yet

Before training, audit image availability, annotation-to-image matching, masks/boxes, duplicates and leakage, class balance, and licensing. Annotation counts alone are not a training-ready image corpus. ModaNet and DeepFashion2 remain research/non-commercial sources under current project constraints.
""")
nb={"cells":cells,"metadata":{"colab":{"name":"Wardrobe_AI_Phase10_Dataset_Profiling.ipynb","provenance":[]},"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},"nbformat":4,"nbformat_minor":5}
out=Path(r"""D:\spideyy\Software Development\wardrobe-os\research\phase10-modanet-df2-acquisition\Wardrobe_AI_Phase10_Dataset_Profiling.ipynb""")
out.write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf-8')
print(out,'cells:',len(cells),'bytes:',out.stat().st_size)
