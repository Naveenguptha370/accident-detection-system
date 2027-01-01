import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import { Camera, Incident } from '../types';

interface Props {
  cameras: Camera[];
  incidents: Incident[];
  height?: string;
}

export const LeafletIncidentMap: React.FC<Props> = ({ cameras, incidents, height = '520px' }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const defaultCenter: [number, number] = cameras[0]?.location
      ? [cameras[0].location.latitude, cameras[0].location.longitude]
      : [17.4401, 78.3808];

    const map = L.map(containerRef.current).setView(defaultCenter, 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const layerGroup = L.layerGroup().addTo(map);

    cameras.forEach((cam) => {
      if (!cam.location) return;
      const color = cam.status === 'monitoring' || cam.status === 'online' ? '#3b82f6' : '#64748b';
      L.circleMarker([cam.location.latitude, cam.location.longitude], {
        radius: 8,
        color,
        fillColor: color,
        fillOpacity: 0.75,
        weight: 2,
      })
        .bindPopup(
          `<div style="font-size:12px"><strong>${cam.name}</strong><br/>${cam.camera_code}<br/>Status: ${cam.status}<br/>Source: ${cam.location.coordinate_source}<br/>${cam.location.latitude.toFixed(4)}, ${cam.location.longitude.toFixed(4)}</div>`,
        )
        .addTo(layerGroup);
    });

    incidents.forEach((inc) => {
      if (inc.latitude == null || inc.longitude == null) return;
      const color =
        inc.status === 'VERIFIED' || inc.status === 'IN_PROGRESS'
          ? '#ef4444'
          : inc.status === 'PENDING_VERIFICATION'
            ? '#f59e0b'
            : inc.status === 'RESOLVED'
              ? '#10b981'
              : '#94a3b8';
      L.circleMarker([inc.latitude, inc.longitude], {
        radius: 11,
        color: '#ffffff',
        fillColor: color,
        fillOpacity: 0.9,
        weight: 2,
      })
        .bindPopup(
          `<div style="font-size:12px"><strong>${inc.incident_code}</strong><br/>${inc.location_description}<br/>Status: ${inc.status}<br/>Severity: ${inc.severity}<br/>Event conf: ${(inc.event_confidence * 100).toFixed(0)}%${inc.is_synthetic_test ? '<br/><em>[DEMO / SYNTHETIC]</em>' : ''}</div>`,
        )
        .addTo(layerGroup);
    });

    return () => {
      map.removeLayer(layerGroup);
    };
  }, [cameras, incidents]);

  return <div ref={containerRef} style={{ height }} className="w-full overflow-hidden rounded-xl border border-slate-700" />;
};
