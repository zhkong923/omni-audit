# Quarter localization

From the repository root, choose a new output folder and run the two commands below.

~~~sh
python -B tools/quarter/quarter.py export quarter-demo
python -B tools/quarter/quarter.py score quarter-demo quarter-demo/mock.jsonl
~~~

The export synthesizes 96 mono WAVs and 192 paired inputs. Each waveform contains one 0.4-second tone. The arms supply either duration alone or explicit time boundaries. Keep key.jsonl separate. The mock selects A throughout, giving 24 correct per arm and zero net change. Supply one JSON object per ID with exactly id and answer. Use A through D or null for failure. Duplicate and missing IDs are rejected. Scoring resamples paired waveforms with a fixed seed. The standalone plan verifier requires the restricted original plan.
