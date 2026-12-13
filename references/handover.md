# Client handover

Deliver a navigable, versioned folder with client-language README, clear filenames, approved masters, stills, technical manifest, QC report and rights notes where appropriate. Separate internal prompts, contracts, credentials, caches and rejected takes from client assets. Keep client-original files unchanged. Avoid ZIP-only client delivery on mobile when a folder is more practical; archives may be useful for complete offline transfer. Never call compressed MP4 uncompressed; say original delivered files, not messaging-app recompression.

Suggested campaign layout:
```
Brand_Campaign_v001/
  README.md
  manifest.json
  01_Publish_Ready/
  02_Key_Visuals/
  03_Editable_Kit/
    Clean_Feed/
    Audio_Stems/
    Brand_Assets/
    Project/
  04_QC/
```

Use names with brand, campaign, version, ratio, resolution, locale when needed. State editability honestly: Level A full timeline/raw shots/3D assets (where contracted); Level B flattened clean picture with editable overlay/audio, no shot-level regeneration freedom; Level C final outputs only. State what is excluded. Deliver approved fonts or licensed links, plugin requirements and app version. Preserve asset relative paths; for AE use Collect Files or equivalent and test from a moved copy. If using ExtendScript, write conservative legacy syntax (var/functions, no ES6 constructs) for portability, validate files before altering a project, keep undo group/try-finally and meaningful error handling. Never silently use branded video as a substitute for missing clean feed. Never treat a .jsx as a saved .aep. A builder must be executed in target AE version, inspect comps and save a real project if full handoff requires it; if not available, mark untested. Check font availability, footage interpretation, audio, framing, logo alpha and exact end-card times in AE.

For external delivery, use least privilege and authorized audience. Default to named-recipient Viewer; only use Anyone with link if user explicitly approves and material is appropriate for public-link access. Never change permission settings or send a message without authorization. Verify intended access from recipient-like context if possible, ensure nested assets inherit correct permissions, and compare uploaded file counts/checksums if accessible. If verification is unavailable, say so. Provide HD previews only when supported and authorized, plus original downloadable assets. Communication: concise summary, formats, link, instructions, known limitations and feedback request; confident but no exaggerated claims.
