#!/usr/bin/env python3
import os
import sys
import time
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def urdf_to_sdf(urdf_path):
    tree = ET.parse(urdf_path)
    root = tree.getroot()

    materials = {}
    for child in root:
        if child.tag == 'material':
            c = child.find('color')
            if c is not None:
                materials[child.get('name')] = c.get('rgba', '1 1 1 1')

    links = {}
    joints = []
    for child in root:
        if child.tag == 'link':
            links[child.get('name')] = child
        elif child.tag == 'joint':
            joints.append(child)

    sdf = ET.Element('sdf', version='1.6')
    model = ET.SubElement(sdf, 'model', name='misty')
    ET.SubElement(model, 'pose').text = '0 0 0 0 0 0'

    for lname, link in links.items():
        sl = ET.SubElement(model, 'link', name=lname)
        ET.SubElement(sl, 'pose').text = '0 0 0 0 0 0'

        inert = link.find('inertial')
        if inert is not None:
            si = ET.SubElement(sl, 'inertial')
            p = inert.find('origin')
            ET.SubElement(si, 'pose').text = f"{p.get('xyz', '0 0 0')} {p.get('rpy', '0 0 0')}" if p is not None else '0 0 0 0 0 0'
            m = inert.find('mass')
            if m is not None:
                ET.SubElement(si, 'mass').text = m.get('value', '0.001')
            inertia = inert.find('inertia')
            if inertia is not None:
                ei = ET.SubElement(si, 'inertia')
                for ax in ['ixx', 'ixy', 'ixz', 'iyy', 'iyz', 'izz']:
                    ET.SubElement(ei, ax).text = inertia.get(ax, '0')

        for idx, vis in enumerate(link.findall('visual')):
            sv = ET.SubElement(sl, 'visual', name=f'v{idx}')
            o = vis.find('origin')
            if o is not None:
                ET.SubElement(sv, 'pose').text = f"{o.get('xyz', '0 0 0')} {o.get('rpy', '0 0 0')}"
            geom = vis.find('geometry')
            if geom is not None:
                sg = ET.SubElement(sv, 'geometry')
                for gc in geom:
                    if gc.tag == 'box':
                        b = ET.SubElement(sg, 'box')
                        ET.SubElement(b, 'size').text = gc.get('size', '1 1 1')
                    elif gc.tag == 'cylinder':
                        c = ET.SubElement(sg, 'cylinder')
                        ET.SubElement(c, 'radius').text = gc.get('radius', '0.1')
                        ET.SubElement(c, 'length').text = gc.get('length', '0.1')
                    elif gc.tag == 'sphere':
                        s = ET.SubElement(sg, 'sphere')
                        ET.SubElement(s, 'radius').text = gc.get('radius', '0.1')
            mat = vis.find('material')
            if mat is not None:
                sm = ET.SubElement(sv, 'material')
                rgba = None
                if mat.get('name') in materials:
                    rgba = materials[mat.get('name')]
                else:
                    c = mat.find('color')
                    if c is not None:
                        rgba = c.get('rgba')
                if rgba:
                    ET.SubElement(sm, 'ambient').text = rgba
                    ET.SubElement(sm, 'diffuse').text = rgba

        for idx, col in enumerate(link.findall('collision')):
            sc = ET.SubElement(sl, 'collision', name=f'c{idx}')
            o = col.find('origin')
            if o is not None:
                ET.SubElement(sc, 'pose').text = f"{o.get('xyz', '0 0 0')} {o.get('rpy', '0 0 0')}"
            geom = col.find('geometry')
            if geom is not None:
                sg = ET.SubElement(sc, 'geometry')
                for gc in geom:
                    if gc.tag == 'box':
                        b = ET.SubElement(sg, 'box')
                        ET.SubElement(b, 'size').text = gc.get('size', '1 1 1')
                    elif gc.tag == 'cylinder':
                        c = ET.SubElement(sg, 'cylinder')
                        ET.SubElement(c, 'radius').text = gc.get('radius', '0.1')
                        ET.SubElement(c, 'length').text = gc.get('length', '0.1')
                    elif gc.tag == 'sphere':
                        s = ET.SubElement(sg, 'sphere')
                        ET.SubElement(s, 'radius').text = gc.get('radius', '0.1')

    for joint in joints:
        jname = joint.get('name')
        jtype = joint.get('type', 'fixed')
        parent = joint.find('parent').text.strip()
        child = joint.find('child').text.strip()

        sj = ET.SubElement(model, 'joint', name=jname, type=jtype)
        ET.SubElement(sj, 'parent').text = parent
        ET.SubElement(sj, 'child').text = child

        o = joint.find('origin')
        if o is not None:
            ET.SubElement(sj, 'pose').text = f"{o.get('xyz', '0 0 0')} {o.get('rpy', '0 0 0')}"

        axis = joint.find('axis')
        limit = joint.find('limit')

        if axis is not None or limit is not None:
            sa = ET.SubElement(sj, 'axis')
            if axis is not None:
                xyz = axis.get('xyz', '0 0 1')
            else:
                xyz = '0 0 1'
            ET.SubElement(sa, 'xyz').text = xyz
            if limit is not None:
                sl = ET.SubElement(sa, 'limit')
                for attr, tag in [('lower', 'lower'), ('upper', 'upper'), ('effort', 'effort'), ('velocity', 'max_velocity')]:
                    v = limit.get(attr)
                    if v:
                        ET.SubElement(sl, tag).text = v

    return ET.tostring(sdf, encoding='unicode')


def main():
    urdf_path = sys.argv[1]
    world_name = sys.argv[2] if len(sys.argv) > 2 else 'default'

    sdf_content = urdf_to_sdf(urdf_path)
    tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.sdf', delete=False)
    tmp.write(sdf_content)
    tmp.close()
    print(f'SDF written to {tmp.name}')

    for i in range(30):
        r = subprocess.run(
            ['gz', 'service', '-s', f'/world/{world_name}/stats',
             '--reqtype', 'gz.msgs.WorldStatistics',
             '--reptype', 'gz.msgs.Boolean',
             '--timeout', '1000'],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            print(f'Gazebo ready after {i+1}s')
            break
        print(f'Waiting for Gazebo... ({i+1}s)')
        time.sleep(1)
    else:
        print('ERROR: Gazebo not ready')
        sys.exit(1)

    create = '/opt/ros/humble/lib/ros_gz_sim/create'
    cmd = [create, '-file', tmp.name, '-name', 'misty',
           '-world', world_name, '-x', '0', '-y', '0', '-z', '0.15']
    print(f'Running: {" ".join(cmd)}')
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    print(f'Return code: {r.returncode}')
    print(f'STDOUT: {r.stdout}')
    print(f'STDERR: {r.stderr}')

    if r.returncode == 0:
        print('SUCCESS')
    else:
        print('FAILED')
        sys.exit(1)


if __name__ == '__main__':
    main()
