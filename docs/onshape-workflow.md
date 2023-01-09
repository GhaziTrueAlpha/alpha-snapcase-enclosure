# SnapCase Studio to Onshape workflow

1. Edit a JSON spec and run: python snapcase.py specs/esp32-bme280.json --out-dir out
2. Open the generated .snapcase.fs file. It is a self-contained Onshape FeatureScript using standard library functions only.
3. In Onshape create a Document, add a Feature Studio tab, paste the generated FeatureScript, and commit it.
4. Open a Part Studio and choose Add custom feature. The feature appears as SnapCase Generated with an empty parameter list.
5. Place the custom feature on the default Top plane. It builds a base solid and a separate lid solid in assembled coordinates, both in millimetres.
6. Optionally create a Variable Studio and import the .onshape-variables.csv file with columns Name, Value, Units, Description. Rename Units to the column header your Variable Studio expects if prompted.
7. Use the variable table to drive assembly placements, drawing notes or further edits; the FeatureScript itself already embeds the solved dimensions.
8. Re-run the CLI after changing any spec value instead of editing FeatureScript constants by hand.

## Design notes

- Cantilever strain uses epsilon = 1.5 * t * y / L^2. --fix-latch lengthens the beam to the smallest 0.01 mm step that satisfies allowable_strain.
- The lid locating flange sits above the board. Inner height reserves clearance + flangeDepth + 1 mm headroom.
- Vent slots are centred on the lid and must clear the flange with a 1 mm margin.
- The generated FeatureScript is verified for balanced brackets, required helper functions and finite numeric literals before it is written.
