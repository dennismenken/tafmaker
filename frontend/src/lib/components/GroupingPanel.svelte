<script lang="ts">
	import { api, type GroupingPreview } from '$lib/api';
	import { projectStore } from '$lib/stores';
	
	let { projectId }: { projectId: number } = $props();
	
	let pattern = $state('');
	let preview = $state<GroupingPreview | null>(null);
	let loading = $state(false);
	let applying = $state(false);
	let error = $state<string | null>(null);
	
	// Common pattern presets
	const presets = [
		{ label: '(Folge XX)', pattern: '\\(Folge (\\d+)\\)' },
		{ label: 'Kapitel XX', pattern: 'Kapitel (\\d+)' },
		{ label: 'Track XX', pattern: 'Track (\\d+)' },
		{ label: 'CD X', pattern: 'CD (\\d+)' },
		{ label: 'Seite A/B', pattern: 'Seite ([AB])' },
		{ label: 'Kassette X', pattern: 'Kassette (\\d+)' },
	];
	
	async function handlePreview() {
		if (!pattern.trim()) {
			error = 'Bitte gib ein Regex-Pattern ein';
			return;
		}
		
		loading = true;
		error = null;
		preview = null;
		
		try {
			preview = await api.previewGrouping(projectId, pattern);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Ungültiges Pattern';
		} finally {
			loading = false;
		}
	}
	
	async function handleApply() {
		if (!preview || preview.groups.length === 0) return;
		
		applying = true;
		error = null;
		
		try {
			await api.applyGrouping(projectId, pattern);
			await projectStore.loadProject(projectId);
			preview = null;
			pattern = '';
		} catch (e) {
			error = e instanceof Error ? e.message : 'Fehler beim Anwenden';
		} finally {
			applying = false;
		}
	}
	
	function selectPreset(p: string) {
		pattern = p;
		handlePreview();
	}
</script>

<div class="grouping-panel">
	<h2 class="section-title">Regex Clustering</h2>
	
	<div class="presets">
		<span class="presets-label">Vorlagen:</span>
		{#each presets as preset}
			<button 
				class="preset-btn"
				class:active={pattern === preset.pattern}
				onclick={() => selectPreset(preset.pattern)}
			>
				{preset.label}
			</button>
		{/each}
	</div>
	
	<div class="input-row">
		<input
			type="text"
			bind:value={pattern}
			placeholder="z.B. \(Folge (\d+)\)"
			onkeydown={(e) => e.key === 'Enter' && handlePreview()}
		/>
		<button 
			class="btn btn-primary"
			onclick={handlePreview}
			disabled={loading || !pattern.trim()}
		>
			{loading ? '...' : 'Preview'}
		</button>
	</div>
	
	<p class="hint">
		Die erste Capture Group <code>(...)</code> bestimmt den Gruppen-Schlüssel
	</p>
	
	{#if error}
		<div class="error-message">{error}</div>
	{/if}
	
	{#if preview}
		<div class="preview-results">
			<div class="preview-header">
				<span class="preview-title">
					{preview.groups.length} Gruppen gefunden
				</span>
				{#if preview.unmatched_count > 0}
					<span class="unmatched-count">
						{preview.unmatched_count} nicht zugeordnet
					</span>
				{/if}
			</div>
			
			<div class="preview-groups">
				{#each preview.groups as group}
					<div class="preview-group">
						<span class="group-name">{group.name}</span>
						<span class="group-count">{group.track_count} Tracks</span>
					</div>
				{/each}
			</div>
			
			<button 
				class="btn btn-accent"
				onclick={handleApply}
				disabled={applying}
			>
				{applying ? 'Wird angewendet...' : 'Gruppierung anwenden'}
			</button>
		</div>
	{/if}
</div>

<style>
	.section-title {
		font-size: 18px;
		font-weight: 600;
		margin-bottom: 16px;
	}
	
	.presets {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		margin-bottom: 16px;
		align-items: center;
	}
	
	.presets-label {
		font-size: 12px;
		color: var(--color-text-dim);
	}
	
	.preset-btn {
		padding: 4px 10px;
		font-size: 12px;
		background: var(--color-bg-lighter);
		color: var(--color-text-muted);
		border-radius: var(--radius-sm);
	}
	
	.preset-btn:hover {
		background: var(--color-border-light);
		color: var(--color-text);
	}
	
	.preset-btn.active {
		background: var(--color-primary-muted);
		color: var(--color-primary);
	}
	
	.input-row {
		display: flex;
		gap: 8px;
		margin-bottom: 8px;
	}
	
	.input-row input {
		flex: 1;
		font-family: monospace;
	}
	
	.hint {
		font-size: 12px;
		color: var(--color-text-dim);
		margin-bottom: 16px;
	}
	
	.hint code {
		background: var(--color-bg-lighter);
		padding: 2px 6px;
		border-radius: 4px;
		color: var(--color-primary);
	}
	
	.error-message {
		padding: 10px 14px;
		background: rgba(255, 71, 87, 0.1);
		border: 1px solid var(--color-error);
		border-radius: var(--radius-md);
		color: var(--color-error);
		font-size: 13px;
		margin-bottom: 16px;
	}
	
	.preview-results {
		padding-top: 16px;
		border-top: 1px solid var(--color-border);
	}
	
	.preview-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 12px;
	}
	
	.preview-title {
		font-weight: 600;
		color: var(--color-primary);
	}
	
	.unmatched-count {
		font-size: 12px;
		color: var(--color-warning);
	}
	
	.preview-groups {
		display: flex;
		flex-direction: column;
		gap: 6px;
		max-height: 200px;
		overflow-y: auto;
		margin-bottom: 16px;
	}
	
	.preview-group {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 8px 12px;
		background: var(--color-bg-dark);
		border-radius: var(--radius-sm);
	}
	
	.group-name {
		font-size: 13px;
		font-weight: 500;
	}
	
	.group-count {
		font-size: 12px;
		color: var(--color-text-dim);
	}
</style>

