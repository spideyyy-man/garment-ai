"""run_all.py - run every extractor then aggregate. Safe to rerun. READ-ONLY on datasets.
Usage:  python -I scripts/run_all.py
Configure dataset locations in config/paths.json (copy config/paths.example.json)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_fashionpedia, extract_imaterialist, extract_deepfashion2, extract_modanet, extract_deepfashion_v1
import aggregate

if __name__ == "__main__":
    for mod in (extract_fashionpedia, extract_imaterialist, extract_deepfashion2,
                extract_modanet, extract_deepfashion_v1):
        try:
            mod.main()
        except Exception as e:
            print(f"ERROR in {mod.__name__}: {e} (continuing)")
    aggregate.main()
