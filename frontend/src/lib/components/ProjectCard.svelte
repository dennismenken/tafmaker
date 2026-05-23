<script lang="ts">
	import type { Project } from '$lib/api';
	import { projectStore } from '$lib/stores';
	import { FolderOpen, Trash2 } from '@lucide/svelte';
	
	let { project }: { project: Project } = $props();
	
	let deleting = $state(false);
	
	async function handleDelete(e: Event) {
		e.preventDefault();
		e.stopPropagation();
		
		if (!confirm(`Projekt "${project.name}" wirklich löschen?`)) return;
		
		deleting = true;
		try {
			await projectStore.deleteProject(project.id);
		} finally {
			deleting = false;
		}
	}
	
	function formatDate(dateStr: string) {
		return new Date(dateStr).toLocaleDateString('de-DE', {
			day: '2-digit',
			month: '2-digit',
			year: 'numeric',
		});
	}
</script>

<a href="/project/{project.id}" class="project-card">
	<div class="card-content">
		<div class="card-icon"><FolderOpen size={36} /></div>
		<div class="card-info">
			<h3 class="card-title">{project.name}</h3>
			{#if project.description}
				<p class="card-description">{project.description}</p>
			{/if}
		</div>
	</div>
	
	<div class="card-stats">
		<div class="stat">
			<span class="stat-value">{project.track_count}</span>
			<span class="stat-label">Tracks</span>
		</div>
		<div class="stat">
			<span class="stat-value">{project.group_count}</span>
			<span class="stat-label">Gruppen</span>
		</div>
	</div>
	
	<div class="card-footer">
		<span class="card-date">Aktualisiert: {formatDate(project.updated_at)}</span>
		<button 
			class="btn btn-ghost btn-sm delete-btn" 
			onclick={handleDelete}
			disabled={deleting}
		>
			{#if deleting}
				...
			{:else}
				<Trash2 size={16} />
			{/if}
		</button>
	</div>
</a>

<style>
	.project-card {
		display: flex;
		flex-direction: column;
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-lg);
		padding: 20px;
		text-decoration: none;
		color: inherit;
		transition: all var(--transition-normal);
	}
	
	.project-card:hover {
		border-color: var(--color-primary);
		transform: translateY(-2px);
		box-shadow: var(--shadow-md);
	}
	
	.card-content {
		display: flex;
		gap: 16px;
		margin-bottom: 16px;
	}
	
	.card-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--color-primary);
		flex-shrink: 0;
	}
	
	.card-info {
		flex: 1;
		min-width: 0;
	}
	
	.card-title {
		font-size: 18px;
		font-weight: 600;
		margin-bottom: 4px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	
	.card-description {
		font-size: 14px;
		color: var(--color-text-muted);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	
	.card-stats {
		display: flex;
		gap: 24px;
		padding: 12px 0;
		border-top: 1px solid var(--color-border);
		border-bottom: 1px solid var(--color-border);
		margin-bottom: 12px;
	}
	
	.stat {
		display: flex;
		flex-direction: column;
	}
	
	.stat-value {
		font-size: 20px;
		font-weight: 600;
		color: var(--color-primary);
	}
	
	.stat-label {
		font-size: 12px;
		color: var(--color-text-dim);
	}
	
	.card-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}
	
	.card-date {
		font-size: 12px;
		color: var(--color-text-dim);
	}
	
	.delete-btn {
		opacity: 0;
		transition: opacity var(--transition-fast);
	}
	
	.project-card:hover .delete-btn {
		opacity: 1;
	}
	
	.delete-btn:hover {
		color: var(--color-error);
	}
</style>

