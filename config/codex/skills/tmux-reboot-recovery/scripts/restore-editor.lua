local dir = assert(vim.env.TMUX_REBOOT_NVIM_SNAPSHOT)
local data = vim.json.decode(table.concat(vim.fn.readfile(dir .. "/buffers.json"), "\n"))

local function digest(path)
  local fd, _, reason = vim.uv.fs_open(path, "r", 0)
  if not fd then return nil, reason == "ENOENT" end
  local st = vim.uv.fs_fstat(fd)
  local bytes = st and st.type == "file" and (st.size == 0 and "" or vim.uv.fs_read(fd, st.size, 0))
  vim.uv.fs_close(fd)
  return bytes and vim.fn.sha256(bytes), false
end

for _, entry in ipairs(data.buffers) do
  if entry.modified then
    local buf
    if entry.name ~= "" and entry.buftype == "" then
      local expected = entry.disk_sha256
      if expected == vim.NIL then expected = nil end
      local current, absent = digest(entry.name)
      if (expected and current == expected) or (not expected and absent) then
        buf = vim.fn.bufadd(entry.name)
        vim.fn.bufload(buf)
      end
    end
    if not buf then
      buf = vim.api.nvim_create_buf(true, false)
      vim.api.nvim_buf_set_name(buf, "recovery://" .. entry.id .. "/" .. vim.fn.fnamemodify(entry.name, ":t"))
      vim.bo[buf].buftype = "acwrite"
      if entry.filetype then vim.bo[buf].filetype = entry.filetype end
    end
    vim.api.nvim_buf_set_lines(buf, 0, -1, false, entry.lines)
    vim.bo[buf].endofline = entry.endofline
    vim.bo[buf].modified = true
    if entry.current or data.current == entry.id then
      vim.api.nvim_win_set_buf(0, buf)
      vim.fn.winrestview(data.view)
    end
  end
end
