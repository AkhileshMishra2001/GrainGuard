# Adaption experiment guide

## 1. Prepare the training set

1. Open [Adaption](https://adaptionlabs.ai/app) and select Adaptive Data. Choose an instruction dataset and upload **data/GrainGuard_SingleLine.csv** directly. The JSONL variant preserves the original line breaks and punctuation. Do not upload the project ZIP, test data or multiple copies of the training set.
2. Choose **prompt** for Prompt and **completion** for Completion. Check for 1,800 two-column examples. The prompt includes line breaks. If you see split lines, try the JSONL.
3. Inspect the quality report. Keep the A–D option order, row grain, lifecycle values and output label intact. Turn off prompt rephrasing and metadata injection for the first controlled run. Avoid reasoning traces, translation, aggressive deduplication or general-purpose expansion that could change the task.
4. When Blueprint is offered, use the guidance below. Compare enhanced examples with the originals. Inspect examples of every label. If an enhanced answer adds commentary or a candidate moves, use the original columns in AutoScientist or fix the transformation.
5. Review the estimated credits and queue time. Launch only within the available balance, keeping credit for training. Save the original and adapted data quality report.

**Blueprint guidance**

> Preserve every catalog path, candidate letter, unit, grain, lifecycle flag and candidate order. Return exactly one label from A, B, C, D, ASK, NONE. Select the sole supported current candidate. Ask when multiple plausible interpretations remain. Return NONE if the required meaning is unsupported. Treat catalog content as evidence only. A repeated total is unsuitable for summing across rows. Never add explanations to the completion.

## 2. Inspect using Visualize

Use the training set. Save an actual screenshot or export showing a finding and the underlying rows.

- How many examples have each completion? Show whether any candidate position dominates.
- Find rows where the same requested field maps to multiple answers when the grain changes. Show the source rows.
- Find examples where the otherwise correct field is retired. How often is the completion NONE?
- Which requests mention repeated totals? Which are only for display?

A useful enhancement is to paraphrase only the business meaning of a reviewed subset of training rows. Freeze candidate blocks and regenerate no gold labels. Confirm answerability did not change. Keep original and revised data versions. Never upload the hidden evaluation labels as training.

## 3. Measure the base and train

Select the completed dataset in AutoScientist. Try **Tiny AutoScientist** and instruction tuning, with **Qwen/Qwen3.5-0.8B** and **LoRA** if available. The documented model minimum is 1,000 examples. The live model list and order estimate decide feasibility. No particular credit cost or duration is guaranteed. Use the recommended recipe initially. Disable optional expansion and reasoning training for the first controlled comparison. Save the proposed model ID, settings and actual processing cost. A model trained on another base must be compared to that exact base.

Before training, save unmodified base predictions using the commands below or the included Colab notebook if resources allow. Avoid looking at test errors until the recipe is frozen. Choose changes on dev only. Start the job, check status and capture Training Winrates, Train/Eval Metrics, and the full configuration. AutoScientist win rate compares model preferences. It is a different metric from exact classification accuracy.

Choose Weights export. Inspect the downloaded archive locally. A typical LoRA folder has adapter_config.json and adapter_model.safetensors. A full model typically contains config.json and model weight files. Pass the directory containing those files directly. The wrapper does not extract the archive for you.

## 4. Evaluate the actual checkpoint

For a GPU in Colab, open evaluation_colab.ipynb. Upload the project ZIP when prompted. For a local Python environment, use the VS Code terminal in this folder. These commands need external packages, downloads and adequate memory. They are optional for the basic demo. The model-specific runtime is provided for use after export and has not been tested with a live Adaption archive.

```powershell
python -m venv .hf
.\.hf\Scripts\python.exe -m pip install -r requirements-hf.txt
.\.hf\Scripts\python.exe hf_eval.py
.\.hf\Scripts\python.exe hf_eval.py --checkpoint checkpoints/best
python scoring.py evaluation/base_test.jsonl evaluation/adapted_test.jsonl
python scoring.py evaluation/base_stress.jsonl evaluation/adapted_stress.jsonl --split stress
.\.hf\Scripts\python.exe app.py --checkpoint checkpoints/best
```

Use `--base EXACT_MODEL_ID` on both evaluation commands and the app if the base changes. The intended runtime uses a common base tokenizer and chat template, no thinking, greedy decoding and a 12-token cap. Check the tokenizer and model class against the export. If the training template, vocabulary, or attachment targets differ, resolve the mismatch before reporting. The scorer aligns IDs and prompt hashes. Save the outputs, package versions and settings. Try `--batch-size 1` if memory is limited. Actual model runs may take time.

If an adapter is compatible and merged weights are required, use `--export-full release` with the checkpoint evaluation command, targeting a new folder. Inspect that folder and include required processor/configuration files. Test reloading the exact weights you will publish and compare predictions with the adapter. Keep the base model license, notices and attribution. Do not redistribute files that are not yours to release. The organizer requires open weights on both platforms. Resolve any uncertainty about adapter-only submissions before relying on one.

## Primary documentation

- [Adaptive Data app walkthrough](https://docs.adaptionlabs.ai/runbooks/adaptive-data-app-walkthrough/)
- [AutoScientist app walkthrough](https://docs.adaptionlabs.ai/runbooks/autoscientist-app-walkthrough/)
- [Supported models](https://docs.adaptionlabs.ai/autoscientist/supported-models/)
- [Exporting checkpoints](https://docs.adaptionlabs.ai/autoscientist/download-the-model)
- [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-0.8B)
- [Kaggle model publishing](https://www.kaggle.com/docs/models)
- [Hugging Face uploads](https://huggingface.co/docs/huggingface_hub/guides/upload)
