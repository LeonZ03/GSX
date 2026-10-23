"""Build a triangulated single-valued X(Y,Z) pilot patch.

Pure mesh helper: it does not access bpy objects, modify modifier stacks, save,
or render. Coordinates are metres; the boundary is kept vertex-for-vertex so
callers can weld it to adjacent patches.
"""
import math

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def _cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _area2(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def _on_segment(a, b, p, eps):
    return (abs(_cross(a, b, p)) <= eps and
            min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps and
            min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps)


def _segments_intersect(a, b, c, d, eps):
    ab_c, ab_d = _cross(a, b, c), _cross(a, b, d)
    cd_a, cd_b = _cross(c, d, a), _cross(c, d, b)
    if (((ab_c > eps and ab_d < -eps) or (ab_c < -eps and ab_d > eps)) and
            ((cd_a > eps and cd_b < -eps) or (cd_a < -eps and cd_b > eps))):
        return True
    return (_on_segment(a, b, c, eps) or _on_segment(a, b, d, eps) or
            _on_segment(c, d, a, eps) or _on_segment(c, d, b, eps))


def _inside(point, polygon):
    y, z = point
    hit = False
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        if (a[1] > z) != (b[1] > z):
            cross_y = (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]
            if y < cross_y:
                hit = not hit
    return hit


def _nearest_boundary_x(point, boundary):
    best_d2 = float('inf')
    best_x = None
    for a, b in zip(boundary, boundary[1:] + boundary[:1]):
        dy, dz = b[1] - a[1], b[2] - a[2]
        den = dy * dy + dz * dz
        t = max(0.0, min(1.0, ((point[0] - a[1]) * dy + (point[1] - a[2]) * dz) / den))
        d2 = (point[0] - a[1] - t * dy) ** 2 + (point[1] - a[2] - t * dz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_x = a[0] + t * (b[0] - a[0])
    return best_d2, best_x


def triangulate_patch(boundary_xyz, step=0.008, interior_samples=None, smooth_interface=None):
    """Return ``(vertices, faces, report)`` for a harmonic X(Y,Z) patch.

    ``boundary_xyz`` is a simple polygon in metres, ordered around its YZ
    projection, with X > 0. Every supplied boundary point is retained exactly
    and in input order in the returned vertex prefix. ``step`` controls the
    interior point spacing. Optional triangulated surface samples supply the
    baseline X field; the solve then fits boundary displacement while retaining
    existing interior curvature. This does not certify reference likeness.
    """
    step = float(step)
    if not math.isfinite(step) or step <= 0.0:
        raise ValueError('step must be finite and positive, in metres')

    boundary = []
    for i, raw in enumerate(boundary_xyz):
        if len(raw) != 3:
            raise ValueError(('boundary point must have 3 coordinates', i))
        p = tuple(float(v) for v in raw)
        if not all(math.isfinite(v) for v in p) or p[0] <= 0.0:
            raise ValueError(('boundary must be finite and on positive X', i, p))
        boundary.append(p)
    if len(boundary) > 1 and boundary[0] == boundary[-1]:
        boundary.pop()
    if len(boundary) < 3:
        raise ValueError('boundary requires at least 3 points')

    yz = [(p[1], p[2]) for p in boundary]
    n = len(yz)
    eps_len = 1e-10
    eps_cross = 1e-18
    for i, (a, b) in enumerate(zip(boundary, boundary[1:] + boundary[:1])):
        if math.hypot(b[1] - a[1], b[2] - a[2]) <= eps_len:
            raise ValueError(('zero-length YZ boundary edge', i, a, b))
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if _segments_intersect(yz[i], yz[(i + 1) % n], yz[j], yz[(j + 1) % n], eps_cross):
                raise ValueError(('self-intersecting YZ boundary', i, j))

    signed_area = 0.5 * _area2(yz)
    if abs(signed_area) <= 1e-12:
        raise ValueError(('degenerate YZ boundary area', signed_area))
    # Keep boundary order exactly as supplied; CDT accepts either winding.
    polygon_area = abs(signed_area)

    points = [Vector((p[1], p[2])) for p in boundary]
    min_y, max_y = min(p[0] for p in yz), max(p[0] for p in yz)
    min_z, max_z = min(p[1] for p in yz), max(p[1] for p in yz)
    row = 0
    z = min_z + step * 0.5
    while z < max_z:
        offset = 0.5 * step if row % 2 else 0.0
        y = min_y + step * 0.5 + offset
        while y < max_y:
            q = (y, z)
            if _inside(q, yz) and _nearest_boundary_x(q, boundary)[0] > (step * 0.15) ** 2:
                points.append(Vector(q))
            y += step
        z += step
        row += 1

    edges = [(i, (i + 1) % n) for i in range(n)]
    out_v, _out_e, out_f, _orig_v, _orig_e, _orig_f = delaunay_2d_cdt(
        points, edges, [list(range(n))], 1, 1e-10, True)
    if not out_f:
        raise ValueError('CDT returned no inside triangles')

    # CDT may reorder vertices. Match each original boundary point in YZ and
    # force its original X exactly; fail if the constrained vertex was dropped.
    yz_out = [(float(p[0]), float(p[1])) for p in out_v]
    boundary_map = []
    for i, q in enumerate(yz):
        matches = [j for j, p in enumerate(yz_out)
                   if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 <= 2.5e-15]
        if not matches:
            raise ValueError(('CDT did not preserve original boundary vertex', i, q))
        boundary_map.append(matches[0])

    used_set = {int(i) for face in out_f for i in face}
    if len(set(boundary_map)) != n:
        raise ValueError('CDT merged distinct boundary vertices')
    if any(i not in used_set for i in boundary_map):
        raise ValueError('CDT output omitted a constrained boundary vertex')
    # Put boundary vertices first and in caller order, making exact seam
    # correspondence trivial for the caller; keep the interior order stable.
    used = list(boundary_map) + sorted(used_set - set(boundary_map))
    remap = {old: new for new, old in enumerate(used)}
    coords = [yz_out[i] for i in used]
    # mathutils stores float32; restore authoritative double boundary values.
    coords[:n] = yz
    faces = []
    areas = []
    for raw_face in out_f:
        if len(raw_face) != 3:
            raise ValueError(('CDT output is not triangulated', tuple(raw_face)))
        face = [remap[int(i)] for i in raw_face]
        signed = 0.5 * _cross(coords[face[0]], coords[face[1]], coords[face[2]])
        area = abs(signed)
        if area <= 1e-12:
            raise ValueError(('triangle area below 1e-12 m^2', tuple(face), area))
        if signed < 0.0:
            face[1], face[2] = face[2], face[1]
        center = tuple(sum(coords[k][axis] for k in face) / 3.0 for axis in range(2))
        if not _inside(center, yz):
            raise ValueError(('CDT triangle outside boundary', tuple(face), center))
        faces.append(tuple(face))
        areas.append(area)

    area_error = abs(sum(areas) - polygon_area)
    if area_error > max(1e-10, polygon_area * 1e-6):
        raise ValueError(('triangulated area mismatch', area_error, polygon_area))

    edge_counts = {}
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            key = tuple(sorted((a, b)))
            edge_counts[key] = edge_counts.get(key, 0) + 1
    if any(count not in (1, 2) for count in edge_counts.values()):
        raise ValueError('triangulation contains a nonmanifold edge')
    boundary_ids = {v for edge, count in edge_counts.items() if count == 1 for v in edge}
    expected_boundary_ids = {remap[v] for v in boundary_map}
    if boundary_ids != expected_boundary_ids:
        raise ValueError(('CDT boundary differs from supplied polygon', len(boundary_ids), n))
    # The polygon intersection check plus CDT area/inside/manifold checks prove
    # the projected triangulation does not overlap or self-cross.

    baseline = [0.] * len(coords)
    if interior_samples is not None:
        from mathutils.bvhtree import BVHTree
        from mathutils.geometry import barycentric_transform
        source_v=[Vector(v) for v in interior_samples['vertices']]
        projected=[Vector((0,v.y,v.z)) for v in source_v]
        source_f=[tuple(f) for f in interior_samples['faces'] if abs(_cross((source_v[f[0]].y,source_v[f[0]].z),(source_v[f[1]].y,source_v[f[1]].z),(source_v[f[2]].y,source_v[f[2]].z)))>1e-14]
        tree=BVHTree.FromPolygons(projected,source_f,all_triangles=True)
        for i,(y,z) in enumerate(coords):
            hit,normal,index,dist=tree.find_nearest(Vector((0,y,z)));assert index is not None
            a,b,c=source_f[index]
            baseline[i]=barycentric_transform(hit,projected[a],projected[b],projected[c],source_v[a],source_v[b],source_v[c]).x
    x = [None] * len(coords)
    for i, out_index in enumerate(boundary_map):
        x[remap[out_index]] = boundary[i][0]-baseline[remap[out_index]]
    boundary_vertices = {remap[j] for j in boundary_map}
    interior = [i for i in range(len(coords)) if i not in boundary_vertices]
    for i in interior:
        _d2, value = _nearest_boundary_x(coords[i], boundary)
        x[i] = value-baseline[i]

    # Cotangent finite-element Laplacian with Dirichlet values on the boundary.
    weights = [dict() for _ in coords]
    for a, b, c in faces:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            ux, uy = coords[i][0] - coords[k][0], coords[i][1] - coords[k][1]
            vx, vy = coords[j][0] - coords[k][0], coords[j][1] - coords[k][1]
            twice_area = abs(ux * vy - uy * vx)
            if twice_area <= 2e-12:
                raise ValueError(('degenerate cotangent triangle', (a, b, c), twice_area))
            w = 0.5 * (ux * vx + uy * vy) / twice_area
            weights[i][j] = weights[i].get(j, 0.0) + w
            weights[j][i] = weights[j].get(i, 0.0) + w
    for i in interior:
        total = sum(weights[i].values())
        if not math.isfinite(total) or total <= 1e-12:
            raise ValueError(('invalid cotangent row sum', i, total))

    tolerance = 1e-10
    max_delta = float('inf')
    iterations = 0
    for iterations in range(1, 10001):
        max_delta = 0.0
        for i in interior:
            entries = weights[i]
            total = sum(entries.values())
            value = sum(x[j] * w for j, w in entries.items()) / total
            if not math.isfinite(value):
                raise ValueError(('nonfinite harmonic X', i, value))
            max_delta = max(max_delta, abs(value - x[i]))
            x[i] = value
        if max_delta <= tolerance:
            break
    else:
        raise ValueError(('harmonic solve did not converge', iterations, max_delta))

    if smooth_interface is not None:
        assert interior_samples is not None
        for i in interior:
            y,z=coords[i];distance=float('inf')
            for a,b in zip(smooth_interface,smooth_interface[1:]):
                dy,dz=b[1]-a[1],b[2]-a[2];den=dy*dy+dz*dz
                if den<1e-18:continue
                t=max(0,min(1,((y-a[1])*dy+(z-a[2])*dz)/den))
                distance=min(distance,math.hypot(y-a[1]-t*dy,z-a[2]-t*dz))
            w=max(0,min(1,distance/.018));w=w*w*(3-2*w)
            x[i]*=w
    vertices = [(float(x[i]+baseline[i]), float(coords[i][0]), float(coords[i][1])) for i in range(len(coords))]
    for i, out_index in enumerate(boundary_map):
        vid = remap[out_index]
        if math.dist(vertices[vid],boundary[i])>1e-12:
            raise ValueError(('boundary coordinate changed', i, vertices[vid], boundary[i]))
        vertices[vid]=boundary[i]

    report = {
        'boundary_vertices': n,
        'interior_vertices': len(interior),
        'vertices': len(vertices),
        'triangles': len(faces),
        'projected_area_m2': polygon_area,
        'triangle_area_sum_m2': sum(areas),
        'area_error_m2': area_error,
        'minimum_triangle_area_m2': min(areas),
        'nonmanifold_edges': 0,
        'boundary_preserved_exactly': True,
        'boundary_self_intersections': 0,
        'projected_self_crossing': False,
        'harmonic_iterations': iterations,
        'harmonic_last_delta_m': max_delta,
        'interior_samples_used': interior_samples is not None,
        'acceptance': 'geometry helper checks passed; evaluated shell, self-intersection in 3D, and photo likeness require separate review',
    }
    return vertices, faces, report
