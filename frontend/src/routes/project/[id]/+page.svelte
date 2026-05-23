<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { projectStore, jobStore } from '$lib/stores';
	import { api } from '$lib/api';
	import DropZone from '$lib/components/DropZone.svelte';
	import GroupingPanel from '$lib/components/GroupingPanel.svelte';
	import GroupList from '$lib/components/GroupList.svelte';
	import TrackList from '$lib/components/TrackList.svelte';
	import JobStatus from '$lib/components/JobStatus.svelte';
	import { AlertTriangle, Music, Download, RefreshCw, CheckCircle } from '@lucide/svelte';
	
	let projectId = $derived(parseInt($page.params.id));
	let uploading = $state(false);
	let uploadProgress = $state(0);
	
	// Watch for job completion to refresh TAF status
	$effect(() => {
		if (jobStore.currentJob?.status === 'completed') {
			projectStore.refreshTafStatus(projectId);
		}
	});
	
	onMount(() => {
		projectStore.loadProject(projectId);
		return () => {
			jobStore.clearJob();
		};
	});
	
	function formatFileSize(bytes: number): string {
		if (bytes < 1024) return bytes + ' B';
		if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
		return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
	}
	
	function formatDate(dateStr: string): string {
		return new Date(dateStr).toLocaleString('de-DE', {
			day: '2-digit',
			month: '2-digit',
			year: 'numeric',
			hour: '2-digit',
			minute: '2-digit',
		});
	}
	
	async function handleFilesDropped(files: File[]) {
		uploading = true;
		uploadProgress = 0;
		
		try {
			// Upload in batches of 20 files
			const batchSize = 20;
			const totalBatches = Math.ceil(files.length / batchSize);
			
			for (let i = 0; i < files.length; i += batchSize) {
				const batch = files.slice(i, i + batchSize);
				await api.uploadTracks(projectId, batch);
				uploadProgress = Math.round(((i + batch.length) / files.length) * 100);
			}
			
			// Reload tracks (which also updates project counts)
			await projectStore.refreshTracks(projectId);
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Upload fehlgeschlagen');
		} finally {
			uploading = false;
			uploadProgress = 0;
		}
	}
	
	async function handleCreateTaf() {
		if (!projectStore.currentProject) return;
		
		try {
			await jobStore.startJob(projectId, projectStore.currentProject.name);
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Fehler beim Starten');
		}
	}
	
	function handleBack() {
		goto('/');
	}
</script>

<svelte:head>
	<title>{projectStore.currentProject?.name ?? 'Projekt'} | TAFmaker</title>
</svelte:head>

<div class="page">
	{#if projectStore.loading && !projectStore.currentProject}
		<div class="loading">
			<div class="spinner"></div>
			<span>Projekt wird geladen...</span>
		</div>
	{:else if projectStore.error}
		<div class="error-box">
			<AlertTriangle size={18} />
			<span>{projectStore.error}</span>
			<button class="btn btn-ghost btn-sm" onclick={handleBack}>Zurück</button>
		</div>
	{:else if projectStore.currentProject}
		<div class="page-header">
			<button class="back-btn" onclick={handleBack}>
				← Zurück
			</button>
			<div class="header-content">
				<h1 class="page-title">{projectStore.currentProject.name}</h1>
				{#if projectStore.currentProject.description}
					<p class="page-subtitle">{projectStore.currentProject.description}</p>
				{/if}
			</div>
			<div class="header-actions">
				{#if projectStore.tafStatus?.available && projectStore.tafStatus.job_id}
					<a 
						href={api.getDownloadUrl(projectStore.tafStatus.job_id)}
						class="btn btn-primary btn-lg btn-icon"
						download
					>
						<Download size={18} />
						<span>TAF herunterladen</span>
					</a>
				{/if}
				<button 
					class="btn btn-accent btn-lg btn-icon"
					onclick={handleCreateTaf}
					disabled={(projectStore.groups.length === 0 && projectStore.tracks.length === 0) || jobStore.currentJob?.status === 'running'}
				>
					{#if projectStore.tafStatus?.available}
						<RefreshCw size={18} />
						<span>TAF neu erstellen</span>
					{:else}
						<Music size={18} />
						<span>TAF erstellen</span>
					{/if}
				</button>
			</div>
		</div>
		
		{#if projectStore.tafStatus?.available && !jobStore.currentJob}
			<div class="taf-available-banner">
				<div class="taf-info">
					<span class="taf-icon"><CheckCircle size={24} /></span>
					<div class="taf-details">
						<strong>TAF-Datei verfügbar</strong>
						<span class="taf-meta">
							{projectStore.tafStatus.filename} · {formatFileSize(projectStore.tafStatus.file_size ?? 0)} · Erstellt: {formatDate(projectStore.tafStatus.created_at ?? '')}
						</span>
					</div>
				</div>
				<a 
					href={api.getDownloadUrl(projectStore.tafStatus.job_id!)}
					class="btn btn-primary btn-icon"
					download
				>
					<Download size={16} />
					<span>Herunterladen</span>
				</a>
			</div>
		{/if}
		
		{#if jobStore.currentJob}
			<JobStatus job={jobStore.currentJob} />
		{/if}
		
		<div class="content-grid">
			<div class="upload-section">
				<h2 class="section-title">Audio-Dateien</h2>
				<DropZone 
					onfiles={handleFilesDropped} 
					{uploading} 
					progress={uploadProgress}
				/>
				
				<div class="stats-bar">
					<span class="stat">
						<strong>{projectStore.currentProject.track_count}</strong> Tracks
					</span>
					<span class="stat">
						<strong>{projectStore.currentProject.group_count}</strong> Gruppen
					</span>
				</div>
			</div>
			
			<div class="grouping-section">
				<GroupingPanel {projectId} />
			</div>
		</div>
		
		{#if projectStore.ungroupedTracks.length > 0}
			<div class="tracks-section">
				<TrackList {projectId} tracks={projectStore.ungroupedTracks} />
			</div>
		{/if}
		
		{#if projectStore.groups.length > 0}
			<div class="groups-section">
				<GroupList {projectId} groups={projectStore.groups} />
			</div>
		{/if}
	{/if}
</div>

<style>
	.page {
		animation: fadeIn 0.3s ease-out;
	}
	
	.loading {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 16px;
		padding: 80px 20px;
		color: var(--color-text-muted);
	}
	
	.spinner {
		width: 40px;
		height: 40px;
		border: 3px solid var(--color-border);
		border-top-color: var(--color-primary);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}
	
	.error-box {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 16px 20px;
		background: rgba(255, 71, 87, 0.1);
		border: 1px solid var(--color-error);
		border-radius: var(--radius-md);
		color: var(--color-error);
	}
	
	.error-box :global(svg) {
		flex-shrink: 0;
	}
	
	.page-header {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-start;
		gap: 20px;
		margin-bottom: 32px;
	}
	
	.back-btn {
		background: transparent;
		color: var(--color-text-muted);
		font-size: 14px;
		padding: 8px 12px;
		border-radius: var(--radius-md);
	}
	
	.back-btn:hover {
		background: var(--color-bg-lighter);
		color: var(--color-text);
	}
	
	.header-content {
		flex: 1;
	}
	
	.page-title {
		font-size: 28px;
		font-weight: 700;
		margin-bottom: 4px;
	}
	
	.page-subtitle {
		color: var(--color-text-muted);
		font-size: 14px;
	}
	
	.header-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 12px;
	}
	
	@media (max-width: 768px) {
		.page-header {
			flex-direction: column;
			align-items: stretch;
		}
		
		.header-actions {
			order: 3;
			width: 100%;
			justify-content: flex-start;
		}
		
		.back-btn {
			align-self: flex-start;
		}
	}
	
	.btn-icon {
		display: inline-flex;
		align-items: center;
		gap: 8px;
	}
	
	.content-grid {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 24px;
		margin-bottom: 32px;
	}
	
	@media (max-width: 900px) {
		.content-grid {
			grid-template-columns: 1fr;
		}
	}
	
	.section-title {
		font-size: 18px;
		font-weight: 600;
		margin-bottom: 16px;
	}
	
	.upload-section {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 20px;
	}
	
	.stats-bar {
		display: flex;
		gap: 24px;
		margin-top: 16px;
		padding-top: 16px;
		border-top: 1px solid var(--color-border);
	}
	
	.stat {
		font-size: 14px;
		color: var(--color-text-muted);
	}
	
	.stat strong {
		color: var(--color-primary);
		margin-right: 4px;
	}
	
	.grouping-section {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 20px;
	}
	
	.tracks-section {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 20px;
		margin-bottom: 24px;
	}
	
	.groups-section {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 20px;
	}
	
	.taf-available-banner {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		padding: 16px 20px;
		background: linear-gradient(135deg, rgba(46, 213, 115, 0.15), rgba(46, 213, 115, 0.05));
		border: 1px solid rgba(46, 213, 115, 0.4);
		border-radius: var(--radius-lg);
		margin-bottom: 24px;
	}
	
	.taf-info {
		display: flex;
		align-items: center;
		gap: 12px;
	}
	
	.taf-icon {
		display: flex;
		align-items: center;
		color: #2ed573;
	}
	
	.taf-details {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	
	.taf-details strong {
		color: #2ed573;
	}
	
	.taf-meta {
		font-size: 12px;
		color: var(--color-text-muted);
	}
</style>

