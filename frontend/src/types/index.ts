export type UserRole =
  | 'administrator'
  | 'emergency_responder'
  | 'traffic_police'
  | 'monitoring_operator';

export interface UserProfile {
  full_name: string;
  phone?: string | null;
  badge_number?: string | null;
  department?: string | null;
  avatar_url?: string | null;
  theme_preference: 'dark' | 'light';
}

export interface User {
  id: number;
  email: string;
  username: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  last_login?: string | null;
  created_at: string;
  profile?: UserProfile | null;
}

export interface CameraLocation {
  id: number;
  camera_id: number;
  address: string;
  intersection?: string | null;
  city: string;
  state?: string | null;
  country: string;
  latitude: number;
  longitude: number;
  coordinate_source: 'fixed_config' | 'mobile_gps';
}

export interface Camera {
  id: number;
  camera_code: string;
  name: string;
  description?: string | null;
  stream_type: 'rtsp' | 'http' | 'file' | 'mock';
  stream_url_masked: string;
  status: 'online' | 'offline' | 'degraded' | 'monitoring' | 'error';
  is_monitoring: boolean;
  fps_target: number;
  resolution: string;
  last_active_at?: string | null;
  location?: CameraLocation | null;
  created_at: string;
  updated_at: string;
}

export type IncidentStatus =
  | 'DETECTED'
  | 'PENDING_VERIFICATION'
  | 'VERIFIED'
  | 'RESPONDER_ASSIGNED'
  | 'IN_PROGRESS'
  | 'RESOLVED'
  | 'FALSE_POSITIVE';

export interface IncidentEvidence {
  id: number;
  evidence_type: string;
  file_path: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  frame_index?: number | null;
  captured_at: string;
}

export interface IncidentUpdate {
  id: number;
  author_id?: number | null;
  update_type: string;
  previous_status?: string | null;
  new_status?: string | null;
  note: string;
  created_at: string;
}

export interface IncidentAssignment {
  id: number;
  incident_id: number;
  responder_id: number;
  assignment_status: string;
  assigned_at: string;
  accepted_at?: string | null;
  arrived_at?: string | null;
  completed_at?: string | null;
  notes?: string | null;
}

export interface Incident {
  id: number;
  incident_code: string;
  camera_id?: number | null;
  status: IncidentStatus;
  severity: 'low' | 'medium' | 'high' | 'critical';
  classification: string;
  detection_confidence: number;
  event_confidence: number;
  evidence_frame_count: number;
  latitude?: number | null;
  longitude?: number | null;
  location_description: string;
  coordinate_source: string;
  detected_at: string;
  verified_at?: string | null;
  resolved_at?: string | null;
  summary: string;
  resolution_notes?: string | null;
  is_synthetic_test: boolean;
  human_verification_required: boolean;
  evidence: IncidentEvidence[];
  updates: IncidentUpdate[];
  assignments: IncidentAssignment[];
}

export interface AlertItem {
  id: number;
  alert_code: string;
  incident_id: number;
  severity: string;
  status: string;
  title: string;
  message: string;
  requires_human_confirmation: boolean;
  acknowledged_at?: string | null;
  escalation_level: number;
  created_at: string;
}

export interface NotificationItem {
  id: number;
  alert_id?: number | null;
  incident_id?: number | null;
  channel: string;
  destination: string;
  status: string;
  subject: string;
  read_at?: string | null;
  created_at: string;
}

export interface ResponderItem {
  id: number;
  user_id: number;
  unit_code: string;
  unit_type: string;
  availability_status: string;
  current_latitude?: number | null;
  current_longitude?: number | null;
  phone?: string | null;
  radio_channel?: string | null;
  active_incident_count: number;
}
