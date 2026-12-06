# Instrumented HM files (to be exported)

This folder is meant to hold the **16 instrumented files of HM-16.20+SCM-8.8** (under `source/Lib/TLibEncoder/` and `source/Lib/TLibCommon/`) that were compiled into the lot C encoder. They hold the probes that split each HM encoding into mode decision, transform and quantization, entropy coding and so on.

**It is empty for now**: those files exist only in the tree on the measuring machine, because CMake clones HM (tag `HM-16.20+SCM-8.8`, from the Fraunhofer HHI GitLab) the first time TMC2 is configured. `../MANIFEST.json` lists them (state `missing`) with their SHA-256.

To fill it, run on the measuring machine:

```sh
python instrumentation/instrumentation_files.py export-hm --tmc2-root <tmc2 tree used for lot C>
```

Then commit `instrumentation/hm/` and `instrumentation/MANIFEST.json` together.
