local dir = assert(vim.env.TMUX_REBOOT_CAPTURE)
local session = vim.v.this_session
local options = vim.o.sessionoptions
vim.opt.sessionoptions:remove("terminal")
local ok, err = pcall(vim.cmd, "mksession! " .. vim.fn.fnameescape(dir .. "/Session.vim"))
vim.o.sessionoptions = options
vim.v.this_session = session
assert(ok, err)

local data = { view = vim.fn.winsaveview(), buffers = {} }
local current = vim.api.nvim_get_current_buf()
for _, buf in ipairs(vim.api.nvim_list_bufs()) do
  if vim.api.nvim_buf_is_loaded(buf) and vim.bo[buf].modified then
    local name = vim.api.nvim_buf_get_name(buf)
    local fd = name ~= "" and vim.uv.fs_open(name, "r", 0)
    local hash
    if fd then
      local st = vim.uv.fs_fstat(fd)
      local bytes = st and st.type == "file" and (st.size == 0 and "" or vim.uv.fs_read(fd, st.size, 0))
      vim.uv.fs_close(fd)
      hash = bytes and vim.fn.sha256(bytes)
    end
    table.insert(data.buffers, {
      id = buf, name = name, modified = true, buftype = vim.bo[buf].buftype,
      endofline = vim.bo[buf].endofline, filetype = vim.bo[buf].filetype,
      disk_sha256 = hash or vim.NIL, current = buf == current,
      lines = vim.api.nvim_buf_get_lines(buf, 0, -1, false),
    })
  end
end
vim.fn.writefile({ vim.json.encode(data) }, dir .. "/buffers.json")
return #data.buffers
