import './Layout.css';
import { Outlet } from 'react-router-dom';
import TopBar from './TopBar';
import SideBar from './SideBar';

function Layout() {
    return (
        <>
            <div className="app-layout">
                <header className="layout-header">
                    <TopBar />
                </header>
                
                <div className="layout-body">
                    <aside className="layout-sidebar">
                        <SideBar />
                    </aside>

                    <main className="layout-main">
                        <Outlet />
                    </main>
                </div>
            </div>
        </>
    )
}

export default Layout;