import './Layout.css';
import { Outlet } from 'react-router-dom';
import TopBar from './TopBar';

function Layout() {
    return (
        <>
            <header>
                <TopBar />
            </header>
            
            <main>
                <Outlet />
            </main>
        </>
    )
}

export default Layout;