import json
import os
import subprocess
import sys
import shutil

def create_version_info():
    """version.json から PyInstaller 用のバージョン情報ファイルを生成します。"""
    if not os.path.exists('build'):
        os.makedirs('build')
        
    with open('version.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    version = data['version']
    build_num = data.get('build', 0)
    
    # バージョン文字列をタプルに変換 (1.0.0, build: 45 -> (1, 0, 0, 45))
    ver_parts = version.split('.')
    while len(ver_parts) < 3:
        ver_parts.append('0')
    ver_tuple = (int(ver_parts[0]), int(ver_parts[1]), int(ver_parts[2]), int(build_num))
    
    # ファイルバージョン文字列 (例: 1.0.0.45)
    ver_str = f"{version}.{build_num}"
    company = data['company']
    copyright = data['copyright']
    description = data['description']

    info = f"""
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
    ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', r'{company}'),
        StringStruct('FileDescription', r'{description}'),
        StringStruct('FileVersion', r'{ver_str}'),
        StringStruct('InternalName', 'File_Manager'),
        StringStruct('LegalCopyright', r'{copyright}'),
        StringStruct('OriginalFilename', 'File_Manager.exe'),
        StringStruct('ProductName', r'{description}'),
        StringStruct('ProductVersion', r'{ver_str}')])
      ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    vinfo_path = os.path.join('build', 'version_info.txt')
    with open(vinfo_path, 'w', encoding='utf-8') as f:
        f.write(info.strip())
    print(f"{vinfo_path} generated.")

def build():
    # 0. build ディレクトリの作成
    if not os.path.exists('build'):
        os.makedirs('build')

    # 1. バージョン情報の生成
    create_version_info()

    # 2. PyInstaller コマンドの構築
    vinfo_abs = os.path.abspath(os.path.join('build', 'version_info.txt'))
    vjson_abs = os.path.abspath('version.json')
    
    # アイコンがある場合は有効にしてください
    # アイコンの設定
    vicon_abs = os.path.abspath(os.path.join('icon', 'app_icon.ico'))
    vicon_dir_abs = os.path.abspath('icon')

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',
        '--windowed',
        f'--icon={vicon_abs}',
        f'--add-data={vjson_abs};.',
        f'--add-data={vicon_dir_abs};icon',
        f'--version-file={vinfo_abs}',
        '--distpath=dist/File_Manager',
        '--specpath=build',
        '--workpath=build',
        '--name=File_Manager',
        '--clean',
    ]

    # Asset フォルダが存在する場合に追加
    if os.path.exists('Asset'):
        cmd.append(f'--add-data={os.path.abspath("Asset")};Asset')

    cmd.append('file_manager.py')

    print(f"Building version {json.load(open('version.json'))['version']}...")
    try:
        subprocess.run(cmd, check=True)
        
        # Recipe フォルダのコピー (exeと同じ階層である dist/File_Manager に配置)
        if os.path.exists('Recipe'):
            dist_dir = os.path.join('dist', 'File_Manager')
            dist_recipe = os.path.join(dist_dir, 'Recipe')
            if os.path.exists(dist_recipe):
                shutil.rmtree(dist_recipe)
            shutil.copytree('Recipe', dist_recipe)
            print(f"Copied 'Recipe' folder to {dist_recipe}")

        print("\nBuild successful! Check the 'dist/File_Manager' folder.")
    except subprocess.CalledProcessError:
        print("\nBuild failed. Make sure pyinstaller is installed.")

if __name__ == '__main__':
    build()
