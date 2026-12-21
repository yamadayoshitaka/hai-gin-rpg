# ENV-01 dependency inventory
Scope: dev2-objects, 12 registration-related workflows.
| Workflow | Python | Node | Dependencies |
|---|---|---|---|
| dev2-chair-image-review | 3.12 | - | pip pillow numpy |
| dev2-object-registration | 3.12 | 22 | apt blender; pip numpy pillow jsonschema |
| dev2-registration-image-input | 3.12 | - | pip pillow numpy |
| dev2-registration-reg02 | system | - | apt blender python3-numpy python3-pil |
| dev2-registration-reg03 | runner default | - | pip numpy |
| dev2-registration-reg04 | runner default | 22 | no explicit Python dependencies |
| dev2-registration-reg05 | runner default | - | no explicit setup |
| dev2-registration-reg06 | runner default | - | no explicit setup |
| dev2-registration-reg07 | - | 22 | no explicit Python dependencies |
| dev2-registration-render | 3.12 | - | apt blender python3-numpy xvfb xauth libgl1-mesa-dri; pip pillow |
| dev2-registration-semantic | 3.12 | - | pip numpy pillow jsonschema |
| dev2-registration-validate | 3.12 | - | pip jsonschema==4.23.0 Pillow==11.3.0 |

All use ubuntu-24.04. Version declarations are not proof of installed versions. REG02 previously passed with system NumPy; registration workflow lacks that explicit dependency. Render failure 50749754353 confirmed missing NumPy in Blender Python. Render repair 992b1d676758136a6bc9508e28b1d70ad84a8223 remains to be verified. ENV-02 should introduce profiles for Python, Node and Blender, record actual versions, and distinguish system Python packages from setup-python packages. No workflow migration in ENV-01.
