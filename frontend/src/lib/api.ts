/**
 * API client for TAFmaker backend
 */

const API_BASE = '/api';

export interface Project {
	id: number;
	name: string;
	description: string | null;
	grouping_pattern: string | null;
	created_at: string;
	updated_at: string;
	track_count: number;
	group_count: number;
}

export interface Track {
	id: number;
	project_id: number;
	group_id: number | null;
	original_filename: string;
	display_name: string;
	position_in_group: number;
	duration_ms: number | null;
	file_path: string;
	created_at: string;
}

export interface TrackGroup {
	id: number;
	project_id: number;
	name: string;
	matched_value: string | null;
	position: number;
	tracks: Track[];
}

export interface GroupingPreview {
	groups: {
		name: string;
		matched_value: string;
		track_count: number;
		tracks: { id: number; filename: string }[];
	}[];
	unmatched_count: number;
	unmatched_tracks: { id: number; filename: string }[];
}

export interface Job {
	id: number;
	project_id: number;
	type: string;
	status: 'pending' | 'running' | 'completed' | 'failed';
	progress: number;
	progress_message: string | null;
	output_file: string | null;
	error_message: string | null;
	created_at: string;
	completed_at: string | null;
}

export interface TafStatus {
	available: boolean;
	job_id: number | null;
	filename: string | null;
	file_size: number | null;
	created_at: string | null;
}

async function request<T>(
	endpoint: string,
	options: RequestInit = {}
): Promise<T> {
	const response = await fetch(`${API_BASE}${endpoint}`, {
		headers: {
			'Content-Type': 'application/json',
			...options.headers,
		},
		...options,
	});

	if (!response.ok) {
		const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
		throw new Error(error.detail || `HTTP ${response.status}`);
	}

	return response.json();
}

// Projects
export const api = {
	// Projects
	async getProjects(): Promise<Project[]> {
		return request('/projects');
	},

	async createProject(name: string, description?: string): Promise<Project> {
		return request('/projects', {
			method: 'POST',
			body: JSON.stringify({ name, description }),
		});
	},

	async getProject(id: number): Promise<Project> {
		return request(`/projects/${id}`);
	},

	async updateProject(
		id: number,
		data: { name?: string; description?: string; grouping_pattern?: string }
	): Promise<Project> {
		return request(`/projects/${id}`, {
			method: 'PUT',
			body: JSON.stringify(data),
		});
	},

	async deleteProject(id: number): Promise<void> {
		await request(`/projects/${id}`, { method: 'DELETE' });
	},

	// Tracks
	async getTracks(projectId: number): Promise<Track[]> {
		return request(`/projects/${projectId}/tracks`);
	},

	async uploadTracks(projectId: number, files: FileList | File[]): Promise<Track[]> {
		const formData = new FormData();
		for (const file of files) {
			formData.append('files', file);
		}

		const response = await fetch(`${API_BASE}/projects/${projectId}/tracks`, {
			method: 'POST',
			body: formData,
		});

		if (!response.ok) {
			const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
			throw new Error(error.detail);
		}

		return response.json();
	},

	async deleteTrack(projectId: number, trackId: number): Promise<void> {
		await request(`/projects/${projectId}/tracks/${trackId}`, { method: 'DELETE' });
	},

	async renameTrack(projectId: number, trackId: number, displayName: string): Promise<Track> {
		return request(`/projects/${projectId}/tracks/${trackId}/rename?display_name=${encodeURIComponent(displayName)}`, {
			method: 'PUT',
		});
	},

	// Groups
	async getGroups(projectId: number): Promise<TrackGroup[]> {
		return request(`/projects/${projectId}/groups`);
	},

	async previewGrouping(projectId: number, pattern: string): Promise<GroupingPreview> {
		return request(`/projects/${projectId}/groups/preview`, {
			method: 'POST',
			body: JSON.stringify({ pattern }),
		});
	},

	async applyGrouping(projectId: number, pattern: string): Promise<void> {
		await request(`/projects/${projectId}/groups/apply`, {
			method: 'POST',
			body: JSON.stringify({ pattern }),
		});
	},

	async updateGroup(
		projectId: number,
		groupId: number,
		data: { name?: string; position?: number }
	): Promise<TrackGroup> {
		return request(`/projects/${projectId}/groups/${groupId}`, {
			method: 'PUT',
			body: JSON.stringify(data),
		});
	},

	async reorderGroups(projectId: number, groupIds: number[]): Promise<TrackGroup[]> {
		return request(`/projects/${projectId}/groups/reorder`, {
			method: 'PUT',
			body: JSON.stringify({ group_ids: groupIds }),
		});
	},

	async reorderTracksInGroup(
		projectId: number,
		groupId: number,
		trackIds: number[]
	): Promise<void> {
		await request(`/projects/${projectId}/groups/${groupId}/tracks/reorder`, {
			method: 'PUT',
			body: JSON.stringify({ track_ids: trackIds }),
		});
	},

	async deleteGroup(projectId: number, groupId: number): Promise<void> {
		await request(`/projects/${projectId}/groups/${groupId}`, { method: 'DELETE' });
	},

	async createGroup(projectId: number, name: string, trackIds?: number[]): Promise<TrackGroup> {
		return request(`/projects/${projectId}/groups`, {
			method: 'POST',
			body: JSON.stringify({ name, track_ids: trackIds }),
		});
	},

	async addTracksToGroup(projectId: number, groupId: number, trackIds: number[]): Promise<void> {
		await request(`/projects/${projectId}/groups/${groupId}/tracks`, {
			method: 'POST',
			body: JSON.stringify({ track_ids: trackIds }),
		});
	},

	async removeTrackFromGroup(projectId: number, groupId: number, trackId: number): Promise<void> {
		await request(`/projects/${projectId}/groups/${groupId}/tracks/${trackId}`, {
			method: 'DELETE',
		});
	},

	async autoGroupSingle(projectId: number): Promise<{ message: string; groups_created: number }> {
		return request(`/projects/${projectId}/groups/auto-single`, {
			method: 'POST',
		});
	},

	// Jobs
	async createTafJob(projectId: number, outputName?: string): Promise<Job> {
		return request(`/jobs/projects/${projectId}/create-taf`, {
			method: 'POST',
			body: JSON.stringify({ output_name: outputName }),
		});
	},

	async getJob(jobId: number): Promise<Job> {
		return request(`/jobs/${jobId}`);
	},

	async getTafStatus(projectId: number): Promise<TafStatus> {
		return request(`/jobs/projects/${projectId}/taf-status`);
	},

	getDownloadUrl(jobId: number): string {
		return `${API_BASE}/jobs/${jobId}/download`;
	},
};

