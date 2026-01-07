/**
 * Svelte 5 runes-based stores for TAFmaker
 */

import { api, type Project, type TrackGroup, type Job, type Track, type TafStatus } from '$lib/api';

// Create reactive state using Svelte 5 runes pattern
class ProjectStore {
	projects = $state<Project[]>([]);
	currentProject = $state<Project | null>(null);
	groups = $state<TrackGroup[]>([]);
	tracks = $state<Track[]>([]);
	tafStatus = $state<TafStatus | null>(null);
	loading = $state(false);
	error = $state<string | null>(null);

	// Computed: ungrouped tracks
	get ungroupedTracks(): Track[] {
		return this.tracks.filter(t => t.group_id === null);
	}

	async loadProjects() {
		this.loading = true;
		this.error = null;
		try {
			this.projects = await api.getProjects();
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load projects';
		} finally {
			this.loading = false;
		}
	}

	async loadProject(id: number) {
		this.loading = true;
		this.error = null;
		try {
			this.currentProject = await api.getProject(id);
			this.groups = await api.getGroups(id);
			this.tracks = await api.getTracks(id);
			this.tafStatus = await api.getTafStatus(id);
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load project';
		} finally {
			this.loading = false;
		}
	}
	
	async refreshTafStatus(projectId: number) {
		try {
			this.tafStatus = await api.getTafStatus(projectId);
		} catch (e) {
			// Silently ignore - TAF status is optional
		}
	}

	async createProject(name: string, description?: string) {
		try {
			const project = await api.createProject(name, description);
			this.projects = [project, ...this.projects];
			return project;
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to create project';
			throw e;
		}
	}

	async deleteProject(id: number) {
		try {
			await api.deleteProject(id);
			this.projects = this.projects.filter(p => p.id !== id);
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to delete project';
			throw e;
		}
	}

	async refreshGroups(projectId: number) {
		try {
			this.groups = await api.getGroups(projectId);
			this.tracks = await api.getTracks(projectId);
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load groups';
		}
	}

	async refreshTracks(projectId: number) {
		try {
			this.tracks = await api.getTracks(projectId);
			// Also refresh the project to get updated counts
			this.currentProject = await api.getProject(projectId);
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Failed to load tracks';
		}
	}

	clearError() {
		this.error = null;
	}
}

class JobStore {
	currentJob = $state<Job | null>(null);
	polling = $state(false);
	private pollInterval: ReturnType<typeof setInterval> | null = null;

	async startJob(projectId: number, outputName?: string) {
		try {
			this.currentJob = await api.createTafJob(projectId, outputName);
			this.startPolling();
		} catch (e) {
			throw e;
		}
	}

	async pollJobStatus() {
		if (!this.currentJob) return;
		
		try {
			this.currentJob = await api.getJob(this.currentJob.id);
			
			if (this.currentJob.status === 'completed' || this.currentJob.status === 'failed') {
				this.stopPolling();
			}
		} catch (e) {
			this.stopPolling();
		}
	}

	startPolling() {
		this.polling = true;
		this.pollInterval = setInterval(() => this.pollJobStatus(), 1000);
	}

	stopPolling() {
		this.polling = false;
		if (this.pollInterval) {
			clearInterval(this.pollInterval);
			this.pollInterval = null;
		}
	}

	clearJob() {
		this.stopPolling();
		this.currentJob = null;
	}
}

export const projectStore = new ProjectStore();
export const jobStore = new JobStore();

