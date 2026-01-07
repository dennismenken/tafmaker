<script lang="ts">
	let { onfiles, uploading = false, progress = 0 }: { 
		onfiles: (files: File[]) => void;
		uploading?: boolean;
		progress?: number;
	} = $props();
	
	let dragOver = $state(false);
	let fileInput: HTMLInputElement;
	
	const SUPPORTED_FORMATS = ['.mp3', '.ogg', '.opus', '.wav', '.m4a', '.aiff', '.flac', '.aac', '.m4b'];
	
	function handleDragOver(e: DragEvent) {
		e.preventDefault();
		dragOver = true;
	}
	
	function handleDragLeave() {
		dragOver = false;
	}
	
	function handleDrop(e: DragEvent) {
		e.preventDefault();
		dragOver = false;
		
		const items = e.dataTransfer?.items;
		if (!items) return;
		
		const files: File[] = [];
		
		// Handle both files and folders
		const processEntry = async (entry: FileSystemEntry): Promise<void> => {
			if (entry.isFile) {
				const file = await new Promise<File>((resolve) => {
					(entry as FileSystemFileEntry).file(resolve);
				});
				if (isAudioFile(file.name)) {
					files.push(file);
				}
			} else if (entry.isDirectory) {
				const reader = (entry as FileSystemDirectoryEntry).createReader();
				const entries = await new Promise<FileSystemEntry[]>((resolve) => {
					reader.readEntries(resolve);
				});
				for (const subEntry of entries) {
					await processEntry(subEntry);
				}
			}
		};
		
		const entries: FileSystemEntry[] = [];
		for (let i = 0; i < items.length; i++) {
			const entry = items[i].webkitGetAsEntry();
			if (entry) entries.push(entry);
		}
		
		Promise.all(entries.map(processEntry)).then(() => {
			if (files.length > 0) {
				// Sort files naturally by name
				files.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
				onfiles(files);
			}
		});
	}
	
	function handleFileSelect(e: Event) {
		const input = e.target as HTMLInputElement;
		if (!input.files?.length) return;
		
		const files = Array.from(input.files).filter(f => isAudioFile(f.name));
		files.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
		
		if (files.length > 0) {
			onfiles(files);
		}
		
		// Reset input
		input.value = '';
	}
	
	function isAudioFile(name: string): boolean {
		const ext = '.' + name.split('.').pop()?.toLowerCase();
		return SUPPORTED_FORMATS.includes(ext);
	}
	
	function handleClick() {
		fileInput?.click();
	}
</script>

<div 
	class="dropzone"
	class:drag-over={dragOver}
	class:uploading
	ondragover={handleDragOver}
	ondragleave={handleDragLeave}
	ondrop={handleDrop}
	onclick={handleClick}
	onkeydown={(e) => e.key === 'Enter' && handleClick()}
	role="button"
	tabindex="0"
>
	<input
		bind:this={fileInput}
		type="file"
		accept={SUPPORTED_FORMATS.join(',')}
		multiple
		onchange={handleFileSelect}
		hidden
	/>
	
	{#if uploading}
		<div class="upload-progress">
			<div class="progress-bar">
				<div class="progress-fill" style="width: {progress}%"></div>
			</div>
			<span class="progress-text">{progress}% hochgeladen</span>
		</div>
	{:else}
		<div class="dropzone-content">
			<div class="dropzone-icon">📂</div>
			<p class="dropzone-text">
				<strong>Dateien oder Ordner hierher ziehen</strong>
				<br />
				<span class="text-muted">oder klicken zum Auswählen</span>
			</p>
			<p class="dropzone-formats">
				{SUPPORTED_FORMATS.join(', ')}
			</p>
		</div>
	{/if}
</div>

<style>
	.dropzone {
		border: 2px dashed var(--color-border);
		border-radius: var(--radius-lg);
		padding: 40px 20px;
		text-align: center;
		cursor: pointer;
		transition: all var(--transition-normal);
		background: var(--color-bg-dark);
	}
	
	.dropzone:hover,
	.dropzone.drag-over {
		border-color: var(--color-primary);
		background: var(--color-primary-muted);
	}
	
	.dropzone.uploading {
		cursor: default;
		border-style: solid;
		border-color: var(--color-primary);
	}
	
	.dropzone-content {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12px;
	}
	
	.dropzone-icon {
		font-size: 48px;
	}
	
	.dropzone-text {
		font-size: 14px;
		line-height: 1.6;
	}
	
	.dropzone-formats {
		font-size: 12px;
		color: var(--color-text-dim);
	}
	
	.upload-progress {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12px;
	}
	
	.progress-bar {
		width: 100%;
		max-width: 300px;
		height: 8px;
		background: var(--color-bg-lighter);
		border-radius: 4px;
		overflow: hidden;
	}
	
	.progress-fill {
		height: 100%;
		background: var(--color-primary);
		transition: width 0.3s ease;
	}
	
	.progress-text {
		font-size: 14px;
		color: var(--color-primary);
	}
</style>

