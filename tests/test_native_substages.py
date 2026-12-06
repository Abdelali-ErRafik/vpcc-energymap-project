"""Counter arithmetic uses explicitly synthetic fixtures, never experiment data."""
import csv
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_harness', ROOT/'harness/run_tmc2_native_substages.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


class SweepTests(unittest.TestCase):
    def test_metric_thread_setting_does_not_override_encoder_audit(self):
        log='\n'.join(f'{p} {v}' for p,v in harness.BASELINE.items())+'\n nbThread 1\n nbThread 0\n'
        self.assertEqual(harness.parameter_mismatches(log,harness.BASELINE),[])
        self.assertIn('nbThread',harness.parameter_mismatches(log.replace('nbThread 1','nbThread 2'),harness.BASELINE))
    def test_full_grid_and_single_parameter_control(self):
        jobs = harness.plan('full',3,20,harness.SWEEPS,'longdress')
        self.assertEqual(len(jobs),216)
        self.assertEqual({j['sequence'] for j in jobs},{'longdress','soldier'})
        keys = set()
        for j in jobs:
            key = (j['parameter'],j['parameter_value'],j['sequence'],j['block_id'])
            self.assertNotIn(key,keys);keys.add(key)
            for p,ref in harness.BASELINE.items():
                self.assertEqual(j[p],j['parameter_value'] if p==j['parameter'] else ref)
        self.assertEqual({j['block_id'] for j in jobs},{1,2,3})
        expected={(p,v,s,b) for p,values in harness.SWEEPS.items() for v in values
                  for s in ('longdress','soldier') for b in (1,2,3)}
        self.assertEqual(keys,expected)

    def test_pilot_is_three_runs_with_identical_control(self):
        jobs=harness.plan('pilot',3,20,harness.SWEEPS,'longdress')
        self.assertEqual(len(jobs),3)
        self.assertEqual([j['profile_enabled'] for j in jobs],[1,0,1])
        for p in harness.BASELINE:self.assertEqual(jobs[0][p],jobs[1][p])

    def test_native_parser_rejects_malformed_and_nonfinite(self):
        for text in ['ENERGYMAP_NATIVE|bad',
                     'ENERGYMAP_NATIVE|stage||nan|1|1|1|direct_rapl|ok|1|0']:
            with self.assertRaises(RuntimeError):harness.parse_native(text)

    def test_estimates_are_separate_from_direct_measurements_in_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            harness.write_csv(out/'results.csv',[dict(run_id='r',status='success',profile_enabled=1,
                parameter='geometryQP',parameter_value=24,sequence='loot')])
            records=[]
            for method,value,status in [('direct_rapl',1,'ok'),('sampled_time_attribution',2,'estimated')]:
                records.append(dict(run_id='r',profile_enabled=1,parameter='geometryQP',parameter_value=24,
                    sequence='loot',stage_name='child',energy_method=method,stage_energy_j=value,
                    stage_wall_ms=10,stage_cpu_ms=9,measurement_status=status,is_reference=1,block_id=1))
            harness.write_csv(out/'stage_energy.csv',records)
            harness.summarize(out)
            with (out/'substage_summary.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),2)
            self.assertEqual({r['mean_stage_energy_j'] for r in rows},{'1.0','2.0'})


class NativeCounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('g++') is None:
            raise unittest.SkipTest('g++ not available: this test compiles the C++ counter probe')
        cls.tmp=tempfile.TemporaryDirectory()
        cls.folder=Path(cls.tmp.name)
        cls.program=cls.folder/'counter_test.cpp'
        cls.program.write_text(r'''
#include "EnergyMapNative.h"
#include <fstream>
#include <chrono>
#include <thread>
#include <cstdlib>
void value(const char* text) {
 std::ofstream(std::string(std::getenv("ENERGYMAP_RAPL_ROOT"))+"/intel-rapl:0/energy_uj") << text;
}
void pause() {std::this_thread::sleep_for(std::chrono::milliseconds(12));}
int main(int argc,char**argv) {
 if(argc>1 && std::string(argv[1])=="missing") {
   energy_map::Parent p("patch_generation");pause();return 0;
 }
 {
   energy_map::Parent p("patch_generation");
   pause();value("999950000");
   {energy_map::Category c(1,energy_map::PATCH);pause();value("100000");}
   pause();value("150000");
 }
 {
   energy_map::Parent p("geometry_video_encoding_d0");
   {energy_map::Category decision(1,energy_map::VIDEO);pause();value("200000");
    {energy_map::Category transform(2,energy_map::VIDEO);pause();value("250000");}
    pause();value("300000");}
   pause();value("350000");
 }
}
''')
        source=ROOT/'instrumentation/tmc2'
        cls.binary=cls.folder/'counter_test'
        subprocess.run(['g++','-std=c++14','-pthread','-I'+str(source),str(cls.program),
                        str(source/'EnergyMapNative.cpp'),'-o',str(cls.binary)],check=True,capture_output=True)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_wraparound_and_exclusive_sampled_accounting(self):
        root=self.folder/'synthetic';domain=root/'intel-rapl:0';domain.mkdir(parents=True)
        (domain/'energy_uj').write_text('999900000')
        (domain/'max_energy_range_uj').write_text('1000000000')
        env=dict(os.environ,ENERGYMAP_NATIVE='1',ENERGYMAP_RAPL_ROOT=str(root),
                 ENERGYMAP_MIN_STAGE_MS='1',ENERGYMAP_SAMPLE_MS='2')
        result=subprocess.run([str(self.binary)],env=env,text=True,capture_output=True,check=True)
        rows=harness.parse_native(result.stdout)
        parents=[r for r in rows if not r['parent_stage']]
        self.assertEqual(len(parents),2)
        self.assertAlmostEqual(float(parents[0]['stage_energy_j']),.25,places=8)
        self.assertAlmostEqual(float(parents[1]['stage_energy_j']),.20,places=8)
        for parent in parents:
            children=[r for r in rows if r['parent_stage']==parent['stage_name']]
            self.assertEqual(len(children),5)
            self.assertAlmostEqual(sum(float(r['stage_wall_ms']) for r in children),float(parent['stage_wall_ms']),places=5)
            self.assertAlmostEqual(sum(float(r['stage_cpu_ms']) for r in children),float(parent['stage_cpu_ms']),places=5)
            self.assertAlmostEqual(sum(float(r['raw_stage_energy_j']) for r in children),float(parent['stage_energy_j']),places=8)
        children=[r for r in rows if r['parent_stage']=='geometry_video_encoding_d0' and int(r['occurrences'])>0]
        self.assertTrue(all(r['measurement_status']=='estimated' for r in children))

    def test_missing_counters_preserve_time_without_inventing_energy(self):
        env=dict(os.environ,ENERGYMAP_NATIVE='1',ENERGYMAP_RAPL_ROOT=str(self.folder/'missing'))
        result=subprocess.run([str(self.binary),'missing'],env=env,text=True,capture_output=True,check=True)
        rows=harness.parse_native(result.stdout)
        self.assertTrue(all(r['stage_energy_j']=='' and r['raw_stage_energy_j']=='' for r in rows))
        self.assertEqual(rows[0]['measurement_status'],'rapl_unavailable')
        self.assertGreater(float(rows[0]['stage_wall_ms']),0)


if __name__=='__main__':unittest.main()
