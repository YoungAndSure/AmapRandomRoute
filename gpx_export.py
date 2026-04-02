def export_to_gpx(route_points, output_path):
    gpx_header = '<?xml version="1.0" encoding="UTF-8"?>\n'
    gpx_header += '<gpx version="1.1" creator="AmapRandomRoute">\n'
    gpx_header += '  <trk>\n'
    gpx_header += '    <name>随机路线</name>\n'
    gpx_header += '    <trkseg>\n'

    gpx_footer = '    </trkseg>\n'
    gpx_footer += '  </trk>\n'
    gpx_footer += '</gpx>\n'

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(gpx_header)
        for lon, lat in route_points:
            f.write(f'      <trkpt lat="{lat}" lon="{lon}"/>\n')
        f.write(gpx_footer)

    return output_path
