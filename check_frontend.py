import os
# List frontend workspace directory
wd = 'frontend/src/app/learn/[domain]/workspace/'
if os.path.exists(frontend_dir):
    for f in sorted(os.listdir(frontend_dir)):
        print(f"  {f}")
else:
    print(f"{frontend_dir} does not exist")
# List learn domain directory
learn_dir = 'frontend/src/app/learn/[domain]/'
if os.path.exists(learn_dir):
    for f in sorted(os.listdir(learn_dir)):
        print(f"  {f}")
else:
    print(f"{learn_dir} does not exist")