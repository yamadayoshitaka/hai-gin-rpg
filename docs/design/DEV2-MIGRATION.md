# DEV2 migration

Status: implementation pending; master reference audit passed.

Reuse data/map-studio/objects.json and object-categories.json without changing IDs. Preserve ASSY, source images, measurements, Blender generators, models, physics and destruction definitions. Audit: 214 unique objects, 117 assemblies, 4505 direct part entries, zero missing object references or empty assemblies.

Rebuild open-world placement, rendering and loading independently; do not import the old world runtime. Audit generator dependencies before extraction. Keep existing assets intact. Separate dev2 CI and publication before deployment; do not modify dev, MAIN, STAGE, PROD or existing public paths.

Next: identify generator entry points and dependencies; implement independent adapter and regression tests. No deployment approved by this record.
