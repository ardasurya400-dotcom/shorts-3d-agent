export type BackdropStyle = 'desk_teal' | 'deep_navy' | 'grid_blueprint' | 'warm_cream';

export interface WordTimestamp {
  word: string;
  start: number;
  end: number;
}

export interface StoryPulse {
  x: number;
  y: number;
  color?: string;
  delay_sec: number;
}

export interface StoryCallout {
  label: string;
  target_x: number;
  target_y: number;
  label_x: number;
  label_y: number;
  delay_sec: number;
}

export interface ActorMove {
  from_x: number;
  from_y: number;
  to_x: number;
  to_y: number;
  hop_height?: number;
  start_sec: number;
  end_sec: number;
}

export interface CameraFocus {
  start_scale: number;
  end_scale: number;
  focus_x: number;
  focus_y: number;
}

export interface TimelineNode {
  label: string;
  color: 'orange' | 'cyan';
  delay_sec: number;
}

export interface ScenePlan {
  id: number;
  start_sec: number;
  duration_sec: number;
  backdrop: BackdropStyle;
  pill_title: string;
  narration: string;
  svg_scene?: string;
  camera?: CameraFocus;
  pulses?: StoryPulse[];
  callouts?: StoryCallout[];
  actor_move?: ActorMove;
  timeline_nodes?: TimelineNode[];
  center_headline?: string;
}

export interface VideoPlan {
  title: string;
  channel_name?: string;
  has_audio: boolean;
  total_duration_sec: number;
  scenes: ScenePlan[];
  words: WordTimestamp[];
}