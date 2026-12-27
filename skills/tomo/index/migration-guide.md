# Migration guides

guide.actions-output | GitHub Actions set-output to GITHUB_OUTPUT | Pass values between workflow steps through a file. | set-output deprecated, deprecated github actions
guide.dotnet-binaryformatter | .NET BinaryFormatter removal | Move to a safe data format. The old one can run hostile data. | binaryformatter obsolete, platformnotsupportedexception binaryformatter, deprecated c#
guide.eslint-flat-config | ESLint eslintrc to flat config | Move lint rules to one JavaScript configuration file. | eslintrc deprecated, eslint couldn't find config, deprecated eslint
guide.flutter-popscope | Flutter WillPopScope to PopScope | Support predictive back by saying in advance whether a page can close. | willpopscope deprecated, back button flutter, predictive back, deprecated flutter
guide.flutter-withopacity | Flutter withOpacity to withValues | Replace the deprecated opacity method on Color without losing precision. | withopacity deprecated, withopacity warning, deprecated flutter
guide.go-ioutil | Go ioutil to io and os | Use the current homes of the file helpers. | ioutil deprecated, deprecated go
guide.godot-instantiate | Godot instance() to instantiate() | Create scenes with the Godot 4 method name. | invalid call nonexistent function instance, godot 3 to 4, old godot code, deprecated godot
guide.godot-tilemap-layer | Godot TileMap to TileMapLayer | Give every tile layer its own node. | tilemap deprecated godot, godot tilemap, deprecated godot
guide.js-clipboard | JavaScript execCommand copy to the Clipboard API | Copy text with a promise-based browser API. | copy to clipboard deprecated, execcommand deprecated, deprecated javascript
guide.js-keycode | JavaScript keyCode to key | Read keys by name instead of number. | keycode deprecated, event.which deprecated, deprecated javascript
guide.js-substr | JavaScript substr to slice | Cut text with a method that is part of the main standard. | substr deprecated, deprecated javascript
guide.mcp-deprecated-features | MCP roots, sampling and logging | Build new MCP servers without features that are scheduled for removal. | mcp sampling deprecated, mcp roots deprecated, latest mcp specification, deprecated model context protocol
guide.next-async-params | Next.js request data becomes asynchronous | Await params, searchParams, cookies and headers. | params should be awaited, cookies should be awaited, next 15 params promise, deprecated next.js
guide.next-proxy | Next.js middleware to proxy | Rename the request layer and check its runtime. | middleware deprecated next, next 16 middleware, deprecated next.js
guide.php-dynamic-properties | PHP dynamic properties | Declare the properties a class uses. | creation of dynamic property is deprecated, deprecated php
guide.python-distutils | Python distutils removal | Replace a module that no longer ships with Python. | no module named distutils, deprecated python
guide.python-pkg-resources | Python pkg_resources to importlib | Read package versions and files with the standard library. | no module named pkg_resources, pkg_resources deprecated, deprecated python
guide.python-utcnow | Python utcnow to an aware datetime | Use a UTC time that knows its time zone. | utcnow deprecated, datetime utc warning, deprecated python
guide.react-create-root | ReactDOM.render to createRoot | Start a React app with the root API that version 19 requires. | reactdom.render is not a function, deprecated react
guide.react-ref-as-prop | React forwardRef to ref as a prop | Remove a wrapper that React 19 no longer needs. | forwardref react 19, deprecated react
guide.rust-static-mut | Rust static mut references | Replace shared mutable globals with safe types. | static_mut_refs, creating a reference to mutable static, deprecated rust
guide.sass-use | Sass @import to @use | Load Sass files as modules with clear names. | sass import deprecated, deprecated sass
guide.sqlalchemy-select | SQLAlchemy Query to select() | Write database queries in the unified 2.0 style. | session.query legacy, sqlalchemy 2 migration, deprecated sqlalchemy
guide.tailwind-v4 | Tailwind CSS 3 to 4 | Upgrade the setup and review visual differences. | tailwind v4 migration, tailwind not working after upgrade, deprecated tailwind css
guide.unity-find-object | Unity FindObjectOfType replacement | Prefer a direct reference to a scene search. | findobjectoftype obsolete, deprecated unity
