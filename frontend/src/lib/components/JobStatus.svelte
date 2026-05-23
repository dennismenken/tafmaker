<script lang="ts">
	import type { Job } from '$lib/api';
	import { api } from '$lib/api';
	import { jobStore } from '$lib/stores';
	import { Clock, Loader2, CheckCircle, XCircle, Download } from '@lucide/svelte';
	
	let { job }: { job: Job } = $props();
	
	function handleDownload() {
		if (job.status === 'completed') {
			window.open(api.getDownloadUrl(job.id), '_blank');
		}
	}
	
	function handleDismiss() {
		jobStore.clearJob();
	}
</script>

<div class="job-status" class:completed={job.status === 'completed'} class:failed={job.status === 'failed'}>
	<div class="status-header">
		{#if job.status === 'pending'}
			<span class="status-icon"><Clock size={20} /></span>
			<span class="status-text">Job wartet...</span>
		{:else if job.status === 'running'}
			<span class="status-icon spinning"><Loader2 size={20} /></span>
			<span class="status-text">
				{job.progress_message || 'Verarbeitung läuft...'}
			</span>
		{:else if job.status === 'completed'}
			<span class="status-icon success"><CheckCircle size={20} /></span>
			<span class="status-text">TAF-Datei erfolgreich erstellt!</span>
		{:else if job.status === 'failed'}
			<span class="status-icon error"><XCircle size={20} /></span>
			<span class="status-text">Fehler: {job.error_message}</span>
		{/if}
		
		<button class="dismiss-btn" onclick={handleDismiss}>×</button>
	</div>
	
	{#if job.status === 'running' || job.status === 'pending'}
		<div class="progress-bar">
			<div class="progress-fill" style="width: {job.progress}%"></div>
		</div>
		<span class="progress-text">{job.progress}%</span>
	{/if}
	
	{#if job.status === 'completed'}
		<button class="btn btn-primary download-btn btn-icon" onclick={handleDownload}>
			<Download size={16} />
			<span>TAF herunterladen</span>
		</button>
	{/if}
</div>

<style>
	.job-status {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 16px 20px;
		margin-bottom: 24px;
		animation: fadeIn 0.3s ease-out;
	}
	
	.job-status.completed {
		border-color: var(--color-success);
		background: rgba(0, 212, 170, 0.1);
	}
	
	.job-status.failed {
		border-color: var(--color-error);
		background: rgba(255, 71, 87, 0.1);
	}
	
	.status-header {
		display: flex;
		align-items: center;
		gap: 12px;
	}
	
	.status-icon {
		display: flex;
		align-items: center;
	}
	
	.status-icon.spinning {
		animation: spin 1s linear infinite;
	}
	
	.status-icon.success {
		color: var(--color-success);
	}
	
	.status-icon.error {
		color: var(--color-error);
	}
	
	.btn-icon {
		display: inline-flex;
		align-items: center;
		gap: 8px;
	}
	
	@keyframes spin {
		from { transform: rotate(0deg); }
		to { transform: rotate(360deg); }
	}
	
	.status-text {
		flex: 1;
		font-weight: 500;
	}
	
	.dismiss-btn {
		width: 28px;
		height: 28px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		color: var(--color-text-muted);
		font-size: 18px;
		border-radius: var(--radius-sm);
	}
	
	.dismiss-btn:hover {
		background: var(--color-bg-lighter);
		color: var(--color-text);
	}
	
	.progress-bar {
		height: 6px;
		background: var(--color-bg-lighter);
		border-radius: 3px;
		overflow: hidden;
		margin-top: 12px;
	}
	
	.progress-fill {
		height: 100%;
		background: var(--color-primary);
		transition: width 0.3s ease;
	}
	
	.progress-text {
		display: block;
		font-size: 12px;
		color: var(--color-text-dim);
		margin-top: 6px;
		text-align: right;
	}
	
	.download-btn {
		margin-top: 12px;
	}
</style>

