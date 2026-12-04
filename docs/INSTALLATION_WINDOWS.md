# Windows installation

## Phase 1: controller-script discovery test

1. Open FL Studio and go to **Options → File settings**.
2. Note the **User data folder** path.
3. Close FL Studio.
4. Copy the `MannFLAI` directory from this repository's `integrations/fl-studio/` folder into `<User data folder>/Settings/Hardware/`.
5. Confirm the final file path is:

   ```text
   <User data folder>/Settings/Hardware/MannFLAI/device_MannFLAI.py
   ```

6. Ensure the file extension is `.py`, not `.py.txt`.
7. Reopen FL Studio and open **Options → MIDI settings**.
8. If you have a MIDI input device, select it and inspect the Controller type list for `MannFL AI (Phase 1 Test) (user)`.
9. Record the original Controller type before changing it. Restore it if your hardware controller no longer behaves as expected.
10. Open **View → Script output** and inspect the script status.

If you have no MIDI input device, skip controller assignment and report that in an issue. Do not change unrelated MIDI settings.

## Reloading

Use the reload control in Script output if available, or restart FL Studio after script edits.

## Rollback

Close FL Studio and remove the `MannFLAI` folder from `Settings/Hardware`. Restore your original controller type in MIDI Settings if you changed it.

## Troubleshooting

- **Script not listed:** verify the folder, filename, first-line `# name=...` declaration, and `.py` extension.
- **Script error:** copy the complete error from Script output into a bug report, after removing any private information.
- **Existing controller stopped working:** restore the controller type you recorded before testing.
